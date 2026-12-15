"""Public entry points, bundle layout and non-destructive upgrade from 0.5."""

import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
import tomllib

import pytest

from memcourier import cli
from memcourier.config import ConfigError, Project, config_path
from memcourier.initialize import initialize
from memcourier.migration import prepare_machine
from memcourier.pet import app
from memcourier.projects import inspect_project, load_gemini_skill_template
from memcourier.resources import resource_path
from memcourier.snapshot import Snapshot


@pytest.fixture
def project(tmp_path, monkeypatch):
    for key in ("USERPROFILE", "HOME"):
        monkeypatch.setenv(key, str(tmp_path))
    root = tmp_path / "demo-app"
    root.mkdir()
    monkeypatch.chdir(root)
    assert config_path().parent.parent == tmp_path / ".config"
    return root


@pytest.fixture
def legacy(project):
    initialize(project, config_path())
    old = config_path().parent.with_name("memsync")
    config_path().parent.rename(old)
    (old / "pet.toml").write_bytes(b'skin = "heterochromia"\n')
    for name in ("skin/idle.png", "fonts/local.ttf"):
        (old / name).parent.mkdir()
        (old / name).write_bytes(b"custom")
    (project / ".ai/memcourier.toml").rename(project / ".ai/memsync.toml")
    (project / "AGENTS.md").write_bytes(
        b"\xef\xbb\xbfuser\r\n<!-- memsync:begin -->\r\n## MemSync rules\r\n"
        b"custom\r\n<!-- memsync:end -->\r\nend")
    return old


def test_entry_points_and_platform_marker():
    metadata = Path(__file__).resolve().parents[1] / "pyproject.toml"
    data = tomllib.loads(metadata.read_text(encoding="utf-8"))["project"]
    assert data["name"] == "memcourier"
    assert data["scripts"] == dict.fromkeys(("memcourier", "memc"), "memcourier.cli:run")
    assert data["gui-scripts"] == {"memcourier-pet": "memcourier.pet.app:main"}
    assert data["dependencies"] == ["PySide6>=6.7; sys_platform == 'win32'"]
    assert data["optional-dependencies"]["pet"] == ["PySide6>=6.7"]


@pytest.mark.parametrize("name", ["memc", "memcourier"])
def test_cli_alias(project, name):
    initialize(project, config_path())
    command = Path(sysconfig.get_path("scripts")) / (name + (".exe" if os.name == "nt" else ""))
    for args, expected in [(["--help"], "MemCourier"), (["status"], "project: demo-app")]:
        result = subprocess.run([command, *args], check=True, capture_output=True, encoding="utf-8")
        assert expected in result.stdout


def test_missing_qt_hint(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "PySide6.QtCore", None)
    assert app.main() == 1
    error = capsys.readouterr().err
    assert 'python -m pip install "memcourier[pet]"' in error
    assert "Traceback" not in error


def test_missing_qt_without_console(monkeypatch):
    messages = []
    monkeypatch.setitem(sys.modules, "PySide6.QtCore", None)
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setattr(sys, "platform", "win32")
    from types import SimpleNamespace
    user32 = SimpleNamespace(MessageBoxW=lambda _, text, title, flags: messages.append((title, text)))
    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(user32=user32), raising=False)
    assert app.main() == 1
    assert messages[0][0] == "MemCourier" and "memcourier[pet]" in messages[0][1]


def test_resources_and_bundle(tmp_path, monkeypatch):
    assets = resource_path("pet", "assets")
    assert len(list(assets.glob("skins/*/*.png"))) == 10
    assert len(list(assets.glob("sounds/*.wav"))) == 4
    assert "MemCourier" in load_gemini_skill_template()
    folder = tmp_path / "中文 bundle" / "memcourier"
    (folder / "templates").mkdir(parents=True)
    (folder / "templates/GEMINI_SKILL.md").write_bytes(b"bundled")
    monkeypatch.setattr(sys, "_MEIPASS", str(folder.parent), raising=False)
    assert load_gemini_skill_template() == "bundled"
    assert resource_path("pet", "assets") == folder / "pet/assets"


def test_profile_import_once(legacy):
    original = (legacy / "config.toml").read_bytes()
    assert prepare_machine() == config_path()
    for name in ("config.toml", "pet.toml", "skin/idle.png", "fonts/local.ttf"):
        assert (config_path().parent / name).read_bytes() == (legacy / name).read_bytes()
    config_path().write_bytes(original + b"# edited")
    prepare_machine()
    assert config_path().read_bytes() == original + b"# edited"
    assert (legacy / "config.toml").read_bytes() == original


def test_profile_conflict_no_partial_copy(legacy):
    new = config_path().parent
    new.mkdir()
    (new / "pet.toml").write_bytes(b"new")
    with pytest.raises(ConfigError, match="冲突"):
        prepare_machine()
    assert not config_path().exists()
    assert (new / "pet.toml").read_bytes() == b"new"


def test_profile_rollback(legacy, monkeypatch):
    replace = os.replace

    def fail_preferences(source, destination):
        if destination.name == "pet.toml":
            raise PermissionError("busy")
        replace(source, destination)

    monkeypatch.setattr(os, "replace", fail_preferences)
    with pytest.raises(PermissionError):
        prepare_machine()
    assert not list(config_path().parent.iterdir())
    assert (legacy / "config.toml").is_file()


def test_project_upgrade(project, legacy):
    state = Snapshot.load(project)
    assert inspect_project(project).project == "demo-app"
    assert cli.main(["init", "--dry-run"]) == 0
    assert not config_path().parent.exists()
    assert not (project / ".ai/memcourier.toml").exists()
    assert cli.main(["init"]) == 0
    assert (project / ".ai/memcourier.toml").read_bytes() == (project / ".ai/memsync.toml").read_bytes()
    assert Snapshot.load(project) == state
    assert (project / "AGENTS.md").read_bytes() == (
        b"\xef\xbb\xbfuser\r\n<!-- memcourier:begin -->\r\n## MemCourier rules\r\n"
        b"custom\r\n<!-- memcourier:end -->\r\nend")
    assert initialize(project, config_path()).actions == ()


def test_legacy_apply_route(project, legacy):
    state = Snapshot.load(project)
    patch = project / "patch.json"
    patch.write_text(json.dumps(dict(schema_version=1, project="demo-app",
        base_revision=state.revision, summary="test",
        operations=[dict(section="下一步", action="append", items=["check"])])), encoding="utf-8")
    args = ["apply", "--route", "--file", str(patch)]
    assert cli.main([*args, "--dry-run"]) == 0
    assert not config_path().parent.exists() and Snapshot.load(project) == state
    assert cli.main(args) == 0
    assert Snapshot.load(project).last_step == "check"
    assert cli.main(args) == 1
    assert len(list((project / ".ai/backups").glob("*.md"))) == 1


def test_project_conflict(project, legacy):
    (project / ".ai/memcourier.toml").write_bytes(Project("other").serialize())
    with pytest.raises(ConfigError, match="不同"):
        Snapshot.load(project)


@pytest.mark.parametrize("extra", [b"<!-- memsync:begin -->", b"<!-- memcourier:end -->"])
def test_conflicting_markers(project, legacy, extra):
    rules = project / "AGENTS.md"
    data = rules.read_bytes() + extra
    rules.write_bytes(data)
    with pytest.raises(ConfigError, match="标记"):
        initialize(project, config_path())
    assert rules.read_bytes() == data
    assert not (project / ".ai/memcourier.toml").exists()
