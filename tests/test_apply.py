import io
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import Mock

import pytest

from memcourier import apply, cli, clipboard, publish
from memcourier.apply import execute_apply, preview_apply, PrivacyBlocked, RevisionConflict
from memcourier.config import config_path, ConfigError
from memcourier.protocol import parse_patch
from memcourier.snapshot import revision, normalize


BODY = """# 项目状态

## 项目目标
- 保留目标

## 长期记忆
原段落有  两个空格
  * 手工排版 🎨

## 已确认决策
- 已确认

## 当前阶段
- 实现

## 最近完成
- 初步验证

## 当前阻塞
- 等待确认
- 等待确认之后的反馈

## 下一步
- 旧计划

## 验证结果
- 保留结果
"""
OLD = BODY.replace("\n", "\r\n").encode("utf-8-sig")
REV = revision(BODY)


def op(section="下一步", action="append", items=None):
    return dict(section=section, action=action, items=["新计划 📚"] if items is None else items)


def patch(**overrides):
    data = dict(schema_version=1, project="notes-demo", base_revision=REV, operations=[op()])
    return json.dumps(data | overrides, ensure_ascii=False)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    home = tmp_path / "test-home"
    home.mkdir()
    for key in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(key, str(home))
    assert config_path() == home / ".config/memcourier/config.toml"
    root = tmp_path / "测试 仓库 📚"
    root.mkdir()
    monkeypatch.chdir(root)
    for module, name in [(clipboard, "read_text"), (clipboard, "write_text"),
                         (publish, "settings"), (publish, "replace_snapshot")]:
        monkeypatch.setattr(module, name, Mock(side_effect=AssertionError("unexpected I/O")))
    assert cli.main(["init", "--project", "notes-demo"]) == 0
    state = root / ".ai/STATE.md"
    state.write_bytes(OLD)
    return state


def run(capsys, *args, code=0):
    capsys.readouterr()
    rc = cli.main(["apply", *args])
    captured = capsys.readouterr()
    output = captured.out + captured.err
    assert rc == code, output
    return output


def unchanged(state):
    assert state.read_bytes() == OLD
    assert not (state.parent / "backups").exists()
    assert not list(state.parent.glob("*.tmp"))


@pytest.mark.parametrize("wrapper", ["{}", "```json\n{}\n```", "```\r\n{}\r\n```"])
def test_shell_and_optional_summary(wrapper):
    value = parse_patch(("\ufeff " + wrapper.format(patch()) + "\n").encode())
    assert value.summary == "" and value.operations[0].items == ("新计划 📚",)


@pytest.mark.parametrize("bad", [
    "", "[]", "{}", "null", patch() + " 还有解释", "请看\n" + patch(),
    patch() + patch(), "```js\n" + patch() + "\n```",
    "```json\n" + patch() + "\n```\n```\n{}\n```",
    patch().replace("{", '{"project":"bad",', 1),
    patch().replace('"items":', '"items":[],"items":'),
    patch().replace('"schema_version": 1,', ""), patch().replace('"action": "append",', ""),
    patch().replace("1,", "NaN,", 1), b"\xff", patch(extra=True),
    patch(schema_version=1.0), patch(schema_version=2), patch(schema_version=True),
    patch(schema_version="1"), patch(operations=[]), patch(operations={}),
    patch(project="../foo"), patch(project="con"), patch(project=2), patch(summary=None),
    patch(base_revision="ABCD1234ABCD"), patch(base_revision="123"), patch(base_revision=42),
    patch(operations=[None]), patch(operations=[op() | {"file": "other"}]),
    patch(operations=[op(section="新增")]), patch(operations=[op(action="delete")]),
    patch(operations=[op(items=[])]), patch(operations=[op(action="remove", items=[])]),
    patch(operations=[op(items="bad")]), patch(operations=[op(items=[None])]),
])
def test_invalid_patches(bad):
    with pytest.raises(ConfigError):
        parse_patch(bad)


@pytest.mark.parametrize("item", ["", "  ", "- ", "# 标题", "  ## 新章节", "- # 一级", "- - ## 标题",
                                  "x\n", "\rx", "x\n## 验证结果", "x\u2028y", "x\x00", "\ud800"])
def test_item_injection(item):
    with pytest.raises(ConfigError):
        parse_patch(patch(operations=[op(items=[item])]))


def test_sequential_changes_and_exact_remove(repo):
    operations = [
        op("已确认决策", items=["- 已确认", "- 新决策", "新决策"]),
        op("当前阻塞", "remove", ["等待确认"]),
        op(action="replace", items=["- 新计划 📚", "删除我"]),
        op(action="remove", items=["- 删除我"]),
        op(items=["新计划 📚", "再下一步"]),
        op("最近完成", "replace", []),
    ]
    plan = preview_apply(patch(operations=operations, summary="新计划"))
    assert plan.summary == "新计划" and plan.old_revision == REV and len(plan.changes) == 4
    assert plan.root == repo.parent.parent.resolve()
    unchanged(repo)
    result = execute_apply(plan)
    assert result.backup.read_bytes() == OLD
    assert re.fullmatch(r"STATE\.\d{8}-\d{6}\." + REV + r"\.md", result.backup.name)
    updated = repo.read_bytes()
    expected = (BODY.replace("- 已确认\n", "- 已确认\n- 新决策\n")
                .replace("- 等待确认\n", "").replace("- 初步验证\n", "")
                .replace("- 旧计划\n", "- 新计划 📚\n- 再下一步\n"))
    assert updated == expected.encode()
    assert revision(expected) == plan.new_revision and plan.chars == len(expected)
    assert not list(repo.parent.glob("*.tmp"))


def test_noop_append_skips_disk(repo):
    plan = preview_apply(patch(operations=[op(items=["- 旧计划", "旧计划"])]))
    assert plan.changes == () and plan.old_revision == plan.new_revision
    assert execute_apply(plan).backup is None
    unchanged(repo)


@pytest.mark.parametrize("change", [
    {"project": "other"},
    {"operations": [op(), op("当前阻塞", "remove", ["等待"])]},
    {"operations": [op(action="remove", items=["旧计划", "不存在"])]},
])
def test_reject_whole_patch(repo, change):
    with pytest.raises(ConfigError):
        preview_apply(patch(**change))
    unchanged(repo)


@pytest.mark.parametrize("bad", [
    BODY.replace("## 项目目标", "## 目标"), BODY.replace("## 长期记忆", "## 下一步"),
    BODY + "## 当前阶段\n", BODY + "## 额外标题\n", "", BODY.replace("## 项目目标", ""),
])
def test_damaged_state(repo, bad):
    repo.write_bytes(bad.encode())
    with pytest.raises(ConfigError, match="人工核对"):
        preview_apply(patch(base_revision=revision(bad)))
    assert repo.read_bytes() == bad.encode()
    assert not (repo.parent / "backups").exists()


@pytest.mark.parametrize("source", ["--stdin", "--file", "--clipboard"])
def test_cli_sources_preview_and_commit(repo, tmp_path, capsys, monkeypatch, source):
    text = "\ufeff```json\r\n" + patch(summary="更新计划") + "\r\n```"
    args = [source]
    if source == "--file":
        path = tmp_path / "补丁 📝.json"
        path.write_bytes(text.encode())
        args.append(str(path))
    elif source == "--clipboard":
        monkeypatch.setattr(clipboard, "read_text", lambda: text)
    cfg = repo.with_name("memcourier.toml")
    cfg.write_bytes(cfg.read_bytes().replace(b"1500", b"10"))
    for dry_run in (True, False):
        if source == "--stdin":
            monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode()), encoding="gbk"))
        output = run(capsys, *args, *(["--dry-run"] if dry_run else []))
        for item in ["notes-demo", str(repo.parent.parent.resolve()), REV + " -> ", "下一步", "append",
                     "新计划 📚", "更新计划", "超过 10 字"]:
            assert item in output
        if dry_run:
            unchanged(repo)
        else:
            assert "memcourier export" in output and "新计划 📚" in repo.read_bytes().decode()
            assert len(list((repo.parent / "backups").glob("*.md"))) == 1


@pytest.mark.parametrize("args", [[], ["--file", "x", "--stdin"], ["--stdin", "--clipboard"]])
def test_exclusive_source(repo, args):
    with pytest.raises(SystemExit) as exc:
        cli.main(["apply", *args])
    assert exc.value.code == 2
    unchanged(repo)


def test_conflict_shows_both_versions(repo, monkeypatch, capsys):
    expected = "0" * 12
    monkeypatch.setattr(clipboard, "read_text", lambda: patch(base_revision=expected))
    output = run(capsys, "--clipboard", code=1)
    assert "版本冲突" in output and REV in output and expected in output
    unchanged(repo)


def test_preview_invalidated_by_edits(repo):
    plan = preview_apply(patch())
    repo.write_bytes(OLD + b"new")
    with pytest.raises(RevisionConflict) as error:
        execute_apply(plan)
    assert error.value.expected == REV
    assert error.value.current == revision(BODY + "new")
    assert repo.read_bytes() == OLD + b"new"
    repo.write_bytes(BODY.encode())
    with pytest.raises(ConfigError, match="原始字节"):
        execute_apply(plan)
    assert not (repo.parent / "backups").exists()


@pytest.mark.parametrize("source", ["summary", "item", "existing"])
def test_privacy_before_preview_and_backup(repo, source, monkeypatch, capsys):
    secret = "password=only-for-test-not-real"
    if source == "summary":
        text = patch(summary=secret)
    elif source == "item":
        text = patch(operations=[op(items=[secret])])
    else:
        repo.write_bytes(OLD + secret.encode())
        text = patch(base_revision=revision(BODY + secret))
    before = repo.read_bytes()
    monkeypatch.setattr(clipboard, "read_text", lambda: text)
    with pytest.raises(PrivacyBlocked) as error:
        preview_apply(text)
    assert error.value.findings[0][1].category == "凭据赋值"
    for flags in [[], ["--dry-run"]]:
        output = run(capsys, "--clipboard", *flags, code=1)
        assert "凭据赋值" in output and "***" in output and "行" in output
        assert "only-for-test" not in output and "新计划" not in output
    assert repo.read_bytes() == before and not (repo.parent / "backups").exists()


def test_deleted_secret_not_exposed_in_preview(repo, capsys, monkeypatch):
    body = BODY.replace("旧计划", "password=should-never-print")
    repo.write_bytes(body.encode())
    text = patch(base_revision=revision(body), operations=[op(action="replace")])
    monkeypatch.setattr(clipboard, "read_text", lambda: text)
    output = run(capsys, "--clipboard", "--dry-run")
    assert "should-never-print" not in output and "敏感行已隐藏" in output


def test_route_from_unrelated_directory(repo, tmp_path, monkeypatch, capsys):
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setattr(clipboard, "read_text", patch)
    run(capsys, "--clipboard", code=1)
    unchanged(repo)
    run(capsys, "--clipboard", "--route")
    assert "新计划" in repo.read_bytes().decode()
    assert not list(other.iterdir())


@pytest.mark.parametrize("mode", ["unknown", "uninitialized", "missing", "relative", "mismatch", "missing-config"])
def test_route_failures(repo, tmp_path, mode):
    if mode == "missing-config":
        config_path().unlink()
    else:
        target = tmp_path / "dest"
        if mode in ("uninitialized", "mismatch"):
            target.mkdir()
        if mode == "mismatch":
            (target / ".ai").mkdir()
            (target / ".ai/STATE.md").write_bytes(OLD)
            (target / ".ai/memcourier.toml").write_bytes(b'schema_version=1\nproject="other"')
        path = "relative" if mode == "relative" else str(target)
        data = f"[projects.notes-demo]\nrepo_path = {json.dumps(path)}\n"
        config_path().write_bytes(b"" if mode == "unknown" else data.encode())
    with pytest.raises(ConfigError):
        preview_apply(patch(), route=True)
    unchanged(repo)


def test_route_changed_after_preview(repo, tmp_path):
    plan = preview_apply(patch(), route=True)
    config_path().write_bytes(f"[projects.notes-demo]\nrepo_path={json.dumps(str(tmp_path))}".encode())
    with pytest.raises(ConfigError, match="repo_path"):
        execute_apply(plan)
    unchanged(repo)


def test_backup_name_collision(repo, monkeypatch):
    clock = Mock()
    clock.now.return_value = datetime(2026, 12, 15, 12)
    monkeypatch.setattr(apply, "datetime", clock)
    directory = repo.parent / "backups"
    directory.mkdir()
    existing = directory / f"STATE.20261215-120000.{REV}.md"
    existing.write_bytes(b"earlier")
    result = execute_apply(preview_apply(patch()))
    assert result.backup.name.endswith(".01.md")
    assert existing.read_bytes() == b"earlier" and result.backup.read_bytes() == OLD


def test_atomic_replace_error(repo, monkeypatch, capsys):
    def locked(source, target):
        assert source.parent == target.parent == repo.parent.resolve()
        assert source.suffix == ".tmp" and target.name == "STATE.md"
        assert "新计划" in source.read_bytes().decode()
        assert len(list((repo.parent / "backups").glob("*.md"))) == 1
        raise PermissionError("locked")
    monkeypatch.setattr(apply.os, "replace", locked)
    monkeypatch.setattr(clipboard, "read_text", patch)
    output = run(capsys, "--clipboard", code=1)
    backup, = (repo.parent / "backups").iterdir()
    assert str(backup.resolve()) in output and backup.read_bytes() == OLD
    assert not list(repo.parent.glob("*.tmp")) and repo.read_bytes() == OLD


def test_backup_failure_stops_write(repo, monkeypatch):
    monkeypatch.setattr(os, "fsync", Mock(side_effect=OSError("disk full")))
    with pytest.raises(ConfigError, match="备份失败"):
        execute_apply(preview_apply(patch()))
    assert repo.read_bytes() == OLD
    assert not list((repo.parent / "backups").iterdir())
    assert not list(repo.parent.glob("*.tmp"))


def test_change_during_write(repo, monkeypatch):
    original = apply._backup
    def race(*args):
        path = original(*args)
        repo.write_bytes(OLD + b"edited")
        return path
    monkeypatch.setattr(apply, "_backup", race)
    with pytest.raises(RevisionConflict):
        execute_apply(preview_apply(patch()))
    assert repo.read_bytes() == OLD + b"edited" and not list(repo.parent.glob("*.tmp"))


def test_two_memcourier_writers(repo):
    plan = preview_apply(patch())
    with apply._exclusive(repo.parent):
        with pytest.raises(ConfigError, match="加锁"):
            execute_apply(plan)
    unchanged(repo)
    execute_apply(plan)


@pytest.mark.skipif(os.name != "nt", reason="Windows only")
def test_unicode_clipboard_reader_mock(monkeypatch):
    text = "同步 📝\n" + patch()
    command = Mock(return_value=subprocess.CompletedProcess([], 0, stdout=text.encode("utf-8-sig")))
    monkeypatch.setattr(subprocess, "run", command)
    assert clipboard.read_text() == text
    assert "UnicodeText" in command.call_args.args[0][-1]
    command.side_effect = subprocess.TimeoutExpired("powershell", 10)
    with pytest.raises(ConfigError, match="剪贴板读取失败"):
        clipboard.read_text()
