import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib

import pytest

from memcourier import cli
from memcourier.config import ConfigError, Project, config_path
from memcourier.initialize import initialize


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = tmp_path / "中文 空格 📔"
    root.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    for key in ("USERPROFILE", "HOME"):
        monkeypatch.setenv(key, str(home))
    monkeypatch.chdir(root)
    assert config_path() == home / ".config/memcourier/config.toml"
    return root


def snapshot(tmp_path):
    return {p.relative_to(tmp_path): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in tmp_path.rglob("*") if p.is_file()}


def test_cli_end_to_end(workspace, tmp_path, capsys):
    assert cli.main(["init", "--project", "notes-demo", "--dry-run"]) == 0
    assert not snapshot(tmp_path)
    assert not (workspace / ".ai").exists()
    assert not config_path().parent.exists()
    assert cli.main(["init", "--project", "notes-demo"]) == 0
    local = tomllib.loads(config_path().read_text(encoding="utf-8"))
    assert local["projects"]["notes-demo"] == {
        "repo_path": str(workspace.resolve()), "publish": False,
    }
    cfg = (workspace / ".ai/memcourier.toml").read_bytes()
    assert Project.load(cfg) == Project("notes-demo", 1500)
    assert b"repo_path" not in cfg
    state = (workspace / ".ai/STATE.md").read_bytes()
    assert b"\r" not in state
    assert [line[3:] for line in state.decode().splitlines() if line.startswith("## ")] == [
        "项目目标", "长期记忆", "已确认决策", "当前阶段", "最近完成", "当前阻塞", "下一步", "验证结果",
    ]
    before = snapshot(tmp_path)
    assert len(before) == 4
    assert cli.main(["init"]) == 0
    assert "无需修改" in capsys.readouterr().out
    assert snapshot(tmp_path) == before


def test_existing_files_preserved(workspace, tmp_path, capsys):
    ai = workspace / ".ai"
    ai.mkdir()
    cfg = b'# original\r\nproject = "demo"\r\nschema_version = 1\r\nwarn_chars = 3\r\n'
    (ai / "memcourier.toml").write_bytes(cfg)
    state = "真实工作进度 📊".encode()
    (ai / "STATE.md").write_bytes(state)
    rules = "\ufeff# 团队规则\r\n不要覆盖".encode()
    (workspace / "AGENTS.md").write_bytes(rules)
    existing = "\ufeff# 设备配置\r\n[projects.demo] # 已有\r\npublish = true\r\n[projects.other]\r\nnote = '原文'".encode()
    config_path().parent.mkdir(parents=True)
    config_path().write_bytes(existing)
    assert cli.main(["init"]) == 0
    assert "超过 3 字" in capsys.readouterr().err
    assert (ai / "STATE.md").read_bytes() == state
    assert (ai / "memcourier.toml").read_bytes() == cfg
    result = (workspace / "AGENTS.md").read_bytes()
    assert result.startswith(rules + b"\r\n\r\n")
    assert result.count(b"<!-- memcourier:begin -->") == 1
    assert "清理过时阻塞" in result.decode()
    data = config_path().read_bytes()
    row = ("repo_path = " + json.dumps(str(workspace.resolve()), ensure_ascii=False) + "\r\n").encode()
    assert data.replace(row, b"") == existing
    before = snapshot(tmp_path)
    assert cli.main(["init"]) == 0
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("bad", [
    "", ".", "../x", r"a\b", "a/b", "COM1", "con", "lpt9", "prn", "nul", "aux",
    "Q", "中文", "a b", "a.", "_a", "a" * 65, "a\n",
])
def test_bad_ids_never_create_files(workspace, bad):
    with pytest.raises(ConfigError):
        initialize(workspace, config_path(), bad)
    assert not list(workspace.iterdir())
    assert not config_path().parent.exists()


def test_inference_and_64_character_limit(workspace):
    with pytest.raises(ConfigError):
        initialize(workspace, config_path())
    folder = workspace / "My-Project_1"
    folder.mkdir()
    assert initialize(folder, config_path()).project == "my-project_1"
    assert initialize(workspace, config_path(), "a" * 64).project == "a" * 64
    assert len(tomllib.loads(config_path().read_text(encoding="utf-8"))["projects"]) == 2


def test_id_conflicts_never_reassign(workspace, tmp_path):
    initialize(workspace, config_path(), "demo")
    other = tmp_path / "other"
    other.mkdir()
    before = snapshot(tmp_path)
    with pytest.raises(ConfigError, match="其他目录"):
        initialize(other, config_path(), "demo")
    with pytest.raises(ConfigError, match="不一致"):
        initialize(workspace, config_path(), "other")
    assert snapshot(tmp_path) == before
    assert not list(other.iterdir())


@pytest.mark.parametrize("raw", [
    'schema_version = true\nproject = "demo"',
    'schema_version = 2\nproject = "demo"',
    'schema_version = 1\nproject = "con"',
    'schema_version = 1\nproject = "demo"\nwarn_chars = true',
    'schema_version = 1\nproject = "demo"\nwarn_chars = 0',
    'schema_version = 1\nproject = "demo"\nwarn_chars = 3.5',
])
def test_invalid_project_config(raw):
    with pytest.raises(ConfigError):
        Project.load(raw.encode())


def test_optional_warning_default():
    assert Project.load(b'project = "abc"\nschema_version = 1').warn_chars == 1500


@pytest.mark.parametrize("bad", [
    b"secret=do_not_echo", b"[projects.demo]\nrepo_path='relative'",
    b"[projects.demo]\npublish=2", b"[projects.demo]\nexport_dir='relative'",
    f'[projects.demo]\nrepo_path="{Path.cwd().anchor.replace(os.sep, "/")}bad\\u0000path"'.encode(),
])
def test_bad_local_config_fails_preflight(workspace, capsys, bad):
    config_path().parent.mkdir(parents=True)
    config_path().write_bytes(bad)
    assert cli.main(["init", "--project", "demo"]) == 1
    assert "do_not_echo" not in capsys.readouterr().err
    assert not list(workspace.iterdir())
    assert config_path().read_bytes() == bad


@pytest.mark.parametrize("raw", [b"<!-- memcourier:begin -->", b"<!-- memcourier:end -->", b"\xff"])
def test_invalid_rules_not_overwritten(workspace, raw):
    rules = workspace / "AGENTS.md"
    rules.write_bytes(raw)
    with pytest.raises(ConfigError):
        initialize(workspace, config_path(), "demo")
    assert rules.read_bytes() == raw
    assert not (workspace / ".ai").exists()


def test_failure_at_last_replace_rolls_back(workspace, monkeypatch, tmp_path):
    rules = workspace / "AGENTS.md"
    rules.write_bytes(b"keep this")
    real_replace = os.replace

    def fail_registration(source, destination):
        if destination == config_path():
            raise PermissionError("locked")
        real_replace(source, destination)

    monkeypatch.setattr(os, "replace", fail_registration)
    assert cli.main(["init", "--project", "demo"]) == 1
    assert rules.read_bytes() == b"keep this"
    assert not list((workspace / ".ai").iterdir())
    assert not config_path().exists()
    assert not list(tmp_path.rglob("*.tmp"))


def test_external_edit_during_init_preserved(workspace, monkeypatch):
    real_replace = os.replace
    rules = workspace / "AGENTS.md"

    def change_rules(source, destination):
        real_replace(source, destination)
        if destination.name == "STATE.md":
            rules.write_bytes(b"external change")

    monkeypatch.setattr(os, "replace", change_rules)
    with pytest.raises(ConfigError, match="已变化"):
        initialize(workspace, config_path(), "demo")
    assert rules.read_bytes() == b"external change"
    assert not list((workspace / ".ai").iterdir())


def test_directory_link_rejected(workspace, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    link = workspace / ".ai"
    if os.name == "nt":
        # Junctions work without the Windows developer-mode symlink privilege.
        import _winapi
        _winapi.CreateJunction(str(outside), str(link))
    else:
        link.symlink_to(outside, target_is_directory=True)
    with pytest.raises(ConfigError, match="链接"):
        initialize(workspace, config_path(), "demo")
    assert not list(outside.iterdir())


def test_module_runs_outside_source_tree(workspace):
    env = os.environ.copy()
    env.pop("PYTHONIOENCODING", None)
    result = subprocess.run(
        [sys.executable, "-m", "memcourier", "init", "--project", "test"],
        capture_output=True, check=True, env=env,
    )
    assert "创建 .ai/STATE.md" in result.stdout.decode("utf-8")
    assert config_path().exists()
