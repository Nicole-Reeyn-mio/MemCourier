"""Phase 2. All projects, user settings, Drive folders and clipboard writes are isolated."""

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from memcourier import cli, clipboard, publish
from memcourier.config import config_path
from memcourier.snapshot import Snapshot, normalize, revision

BODY = "# 文档 📚\n## 下一步\n- 先验证\n1. 准备测试 🔧\n\n## 验证结果\n- 结果不属于下一步\n"
REV = hashlib.sha256(BODY.encode()).hexdigest()[:12]


@pytest.fixture
def project(tmp_path, monkeypatch):
    home = tmp_path / "虚拟 用户"
    root = tmp_path / "项目 📚"
    drive = tmp_path / "模拟 云盘 💾"
    for path in (home, root, drive):
        path.mkdir()
    monkeypatch.chdir(root)
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    assert config_path() == home / ".config/memcourier/config.toml"
    assert cli.main(["init", "--project", "notes-demo"]) == 0
    state = root / ".ai/STATE.md"
    state.write_bytes(BODY.replace("\n", "\r\n").encode("utf-8-sig"))
    fake = Mock()
    monkeypatch.setattr(clipboard, "write_text", fake)
    return state, drive, fake


def setup_config(folder=None, *, override=None, enabled=True):
    text = ""
    if folder is not None:
        text += f"[defaults]\nexport_dir = {json.dumps(str(folder), ensure_ascii=False)}\n"
    text += f"[projects.notes-demo]\npublish = {str(enabled).lower()}\n"
    if override is not None:
        text += f"export_dir = {json.dumps(str(override), ensure_ascii=False)}\n"
    config_path().write_bytes(text.replace("\n", "\r\n").encode("utf-8-sig"))


def run(capsys, *args, code=0):
    capsys.readouterr()
    result = cli.main(list(args))
    captured = capsys.readouterr()
    output = captured.out + captured.err
    assert result == code, output
    return output


@pytest.mark.parametrize("newline", ["\r\n", "\n", "\r"])
@pytest.mark.parametrize("enc", ["utf-8", "utf-8-sig"])
def test_revision_body_only(newline, enc):
    body = normalize(BODY.replace("\n", newline).encode(enc))
    assert body == BODY and revision(body) == REV
    assert revision(body.rstrip()) != REV
    assert revision("abc") == "ba7816bf8f01"


def test_status_lifecycle_and_snapshot_format(project, capsys):
    state, drive, fake = project
    source = state.read_bytes()
    setup_config(drive)
    target = drive / "notes-demo.snapshot.txt"
    out = run(capsys, "status")
    for item in ("project: notes-demo", f"revision: {REV}", "前 6 位 " + REV[:6],
                 "准备测试 🔧", f"{len(BODY)} 字符", "1500", "publish: true",
                 str(drive), str(target), "not exported"):
        assert item in out
    assert "结果不属于" not in out and "先验证" not in out
    preview = run(capsys, "export", "--dry-run")
    assert str(target) in preview and REV in preview
    assert not list(drive.iterdir())
    out = run(capsys, "export")
    raw = target.read_bytes()
    assert f"{len(raw)} bytes" in preview and f"{len(raw)} bytes" in out
    assert b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf")
    lines = raw.decode().split("\n")
    assert lines[:3] == ["---", "project: notes-demo", f"revision: {REV}"]
    assert datetime.fromisoformat(lines[3].removeprefix("exported_at: ")).utcoffset() is not None
    assert lines[4:7] == ["source: .ai/STATE.md", "---", ""]
    assert "\n".join(lines[7:]) == BODY
    assert state.read_bytes() == source
    assert "synced" in run(capsys, "status")
    run(capsys, "copy")
    copied = fake.call_args.args[0].split("\n")
    assert copied[:3] == lines[:3] and copied[4:] == lines[4:]
    state.write_bytes(b"## new\n")
    assert "outdated" in run(capsys, "status")
    run(capsys, "export", "--dry-run")
    assert target.read_bytes() == raw
    run(capsys, "export")
    assert "synced" in run(capsys, "status")


@pytest.mark.parametrize("header", ["", "---\n---\n", "---\nproject: other\nrevision: " + REV + "\n---\n",
                                   "---\nproject: notes-demo\nrevision: BAD\n---\n"])
def test_invalid_header_not_reported_synced(project, capsys, header):
    _, drive, _ = project
    setup_config(drive)
    (drive / "notes-demo.snapshot.txt").write_bytes((header + f"\nrevision: {REV}").encode())
    assert "unknown" in run(capsys, "status")


@pytest.mark.parametrize("body", ["## 下一步\n- \n## 验证结果\n- 123", "还没有下一步", "## 下一步\n \n"])
def test_empty_last_step(project, capsys, body):
    state, _, _ = project
    state.write_bytes(body.encode())
    assert "最后一条）: 空" in run(capsys, "status")


def test_warn_never_truncates(project, capsys):
    state, drive, fake = project
    setup_config(drive)
    cfg = state.with_name("memcourier.toml")
    cfg.write_bytes(cfg.read_bytes().replace(b"1500", b"15"))
    for args in [("status",), ("export", "--dry-run"), ("export",), ("copy",)]:
        assert "超过 15 字" in run(capsys, *args)
    assert (drive / "notes-demo.snapshot.txt").read_bytes().endswith(BODY.encode())
    assert fake.call_args.args[0].endswith(BODY)


@pytest.mark.parametrize("legacy", [False, True])
def test_project_override_and_legacy_config(project, tmp_path, capsys, legacy):
    _, drive, _ = project
    other = tmp_path / "独立"
    other.mkdir()
    setup_config(None if legacy else drive, override=other)
    assert str(other) in run(capsys, "status")
    run(capsys, "export")
    assert not list(drive.iterdir())
    assert (other / "notes-demo.snapshot.txt").exists()


@pytest.mark.parametrize("mode", ["disabled", "missing", "no-config", "unmounted"])
def test_copy_without_publishing(project, capsys, mode):
    state, drive, fake = project
    if mode == "no-config":
        config_path().unlink()
    elif mode == "missing":
        setup_config()
    else:
        setup_config(drive, enabled=mode != "disabled")
        if mode == "unmounted":
            drive.rmdir()
    out = run(capsys, "status")
    assert {"disabled": "publish: false", "missing": "未配置", "no-config": "未配置",
            "unmounted": "unavailable"}[mode] in out
    for flags in ([], ["--dry-run"]):
        error = run(capsys, "export", *flags, code=1)
        assert ("publish = true" if mode == "disabled" else "export_dir") in error
    run(capsys, "copy")
    fake.assert_called_once()
    assert fake.call_args.args[0].endswith(BODY)
    if mode == "unmounted":
        assert not drive.exists()
    else:
        assert not list(drive.iterdir())


def test_copy_independent_of_broken_local_config(project, capsys):
    _, _, fake = project
    config_path().write_bytes(b"malformed")
    run(capsys, "copy")
    fake.assert_called_once()
    run(capsys, "export", code=1)


def test_refuse_invalid_folder_and_mismatched_repo(project, tmp_path, capsys):
    _, drive, _ = project
    setup_config("relative")
    assert "绝对路径" in run(capsys, "export", code=1)
    setup_config(drive)
    with config_path().open("ab") as f:
        f.write(f"repo_path = {json.dumps(str(tmp_path))}\n".encode())
    assert "其他目录" in run(capsys, "export", code=1)
    assert not list(drive.iterdir())


@pytest.mark.parametrize("failures", [0, 2, 4])
def test_atomic_replace_and_retries(project, monkeypatch, capsys, failures):
    _, drive, _ = project
    setup_config(drive)
    target = drive / "notes-demo.snapshot.txt"
    target.write_bytes(b"old data")
    unrelated = drive / "unrelated.tmp"
    unrelated.write_bytes(b"not ours")
    real_replace = os.replace
    calls, delays = [], []
    def locked(source, dest):
        calls.append(source)
        assert source.parent == target.parent and source.suffix == ".tmp"
        assert source.read_bytes().endswith(BODY.encode())
        assert dest == target and dest.read_bytes() == b"old data"
        if len(calls) <= failures:
            raise PermissionError("Drive locked")
        real_replace(source, dest)
    monkeypatch.setattr(publish.os, "replace", locked)
    monkeypatch.setattr(publish.time, "sleep", delays.append)
    run(capsys, "export", code=int(failures == 4))
    assert len(calls) == min(failures + 1, 4) and len(set(calls)) == 1
    assert delays == [0.2, 0.5, 1.0][:failures]
    assert set(drive.iterdir()) == {target, unrelated}
    assert unrelated.read_bytes() == b"not ours"
    if failures == 4:
        assert target.read_bytes() == b"old data"
    else:
        assert target.read_bytes().endswith(BODY.encode())


def test_disk_failure_preserves_old_snapshot(project, monkeypatch, capsys):
    _, drive, _ = project
    setup_config(drive)
    target = drive / "notes-demo.snapshot.txt"
    target.write_bytes(b"safe")
    monkeypatch.setattr(publish.os, "fsync", Mock(side_effect=OSError("disk full")))
    run(capsys, "export", code=1)
    assert list(drive.iterdir()) == [target] and target.read_bytes() == b"safe"


@pytest.mark.parametrize("raw", [b"bad\x00text", b"\xff", None])
def test_invalid_state_prevents_writes(project, capsys, raw):
    state, drive, fake = project
    setup_config(drive)
    if raw is None:
        state.unlink()
    else:
        state.write_bytes(raw)
    for command in ("copy", "export", "status"):
        run(capsys, command, code=1)
    fake.assert_not_called()
    assert not list(drive.iterdir())


def test_denied_and_invalid_destinations(project, monkeypatch, capsys):
    _, drive, _ = project
    setup_config(drive)
    target = drive / "notes-demo.snapshot.txt"
    target.mkdir()
    assert "unavailable" in run(capsys, "status")
    run(capsys, "export", "--dry-run", code=1)
    target.rmdir()
    monkeypatch.setattr(publish.os, "access", lambda *args: False)
    assert "不可写" in run(capsys, "export", "--dry-run", code=1)
    assert not list(drive.iterdir())


@pytest.mark.parametrize(("secret", "category"), [
    ("-----BEGIN PRIVATE KEY-----", "私钥"),
    ("-----BEGIN OPENSSH PRIVATE KEY-----", "私钥"),
    ("-----BEGIN RSA PRIVATE KEY-----", "私钥"),
    ("sk-proj-" + "f" * 32, "AI 密钥"),
    ("AIza" + "f" * 35, "Google API"),
    ("ghp_" + "f" * 36, "GitHub"),
    ("gho_" + "f" * 36, "GitHub"),
    ("github_pat_" + "1f_" * 24, "GitHub"),
    ("AKIA" + "F" * 16, "AWS"),
    ("xoxb-1234-5678-" + "f" * 20, "Slack"),
    ("xoxp-1234-5678-" + "f" * 20, "Slack"),
    ("Bearer fake-only-token-" + "f" * 16, "Bearer"),
    ("api_key=private-test-value", "凭据赋值"),
    ('"password": "private test value"', "凭据赋值"),
    ("SECRET = '测试凭据仅供验证'", "凭据赋值"),
    ("OPENAI_API_KEY=demo-realistic-value", "凭据赋值"),
])
def test_privacy_checks_before_any_output(project, capsys, monkeypatch, secret, category):
    state, drive, fake = project
    setup_config(drive)
    state.write_bytes(("## 下一步\r\n- " + secret + "\r\n").encode("utf-8-sig"))
    target = drive / "notes-demo.snapshot.txt"
    target.write_bytes(b"existing")
    guard = Mock(side_effect=AssertionError("no temp file allowed"))
    monkeypatch.setattr(publish.tempfile, "NamedTemporaryFile", guard)
    for args in (["copy"], ["export", "--dry-run"], ["export"]):
        error = run(capsys, *args, code=1)
        assert "第 2 行" in error and category in error and "***" in error
        assert secret not in error and "private-test-value" not in error
    assert secret not in run(capsys, "status")
    assert list(drive.iterdir()) == [target] and target.read_bytes() == b"existing"
    guard.assert_not_called()
    fake.assert_not_called()


def test_no_false_positive_for_documentation(project, capsys):
    state, drive, fake = project
    setup_config(drive)
    examples = [
        "v1.2.3 任务 task-123456789 Git SHA " + "af" * 32,
        "文档中只列出 sk-、AIza、ghp_、gho_、AKIA、xoxb-、xoxp-、github_pat_ 等前缀。",
        "api_key=... password=*** secret=<placeholder> secret=''",
        'api_key=' + '$' + '{API_KEY} password=YOUR_PASSWORD secret=REDACTED',
        "引用 Bearer <token> 和 api_key=YOUR_API_KEY_HERE",
        "已解决中文乱码，下一步核对哈希值。🔧",
    ]
    state.write_bytes("\n".join(examples).encode())
    run(capsys, "export")
    run(capsys, "copy")
    fake.assert_called_once()
