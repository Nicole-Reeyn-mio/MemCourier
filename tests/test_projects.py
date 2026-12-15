"""Registry edits and enrollment through pure Python APIs."""

from pathlib import Path
import tomllib

import pytest

from memcourier.config import ConfigError, Project, config_path, validate_id
from memcourier.projects import (enroll_project, finish_enrollment, inspect_project,
                              load_gemini_skill_template, suggest_project_id)
from memcourier.registry import (default_export_dir, registered_projects, set_default_export_dir,
                              set_publish, unregister_project)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    for key in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(key, str(tmp_path))
    assert config_path().is_relative_to(tmp_path)
    monkeypatch.chdir(tmp_path)


@pytest.mark.parametrize("folder,slug", [
    ("Demo Notes_01", "demo-notes-01"), ("中文 目录", "project-1"), ("🚀", "project-1"),
    ("__Hello++World---", "hello-world"), ("CON", "project-1"), ("2 中文 ABC", "2-abc"),
    ("A" * 90, "a" * 64), ("99", "99"),
])
def test_suggestions(folder, slug):
    assert validate_id(suggest_project_id(Path(folder))) == slug


def test_template():
    source = Path(__file__).resolve().parents[1] / "src/memcourier/templates/GEMINI_SKILL.md"
    assert load_gemini_skill_template() == source.read_text(encoding="utf-8")


def test_edit_existing_registry(tmp_path):
    path = config_path()
    path.parent.mkdir(parents=True)
    other = f"[projects.b]\nrepo_path = '{tmp_path}'\n# 说明\npublish = false\n"
    path.write_bytes(("# 设备\n[defaults]  # 路径\nexport_dir = 'old#dir' # 保留\n"
                      "other = [1, 2]\n[projects.'a'] # 项目\n'publish' = false  # 开关\n"
                      f"repo_path = '{tmp_path}'\n\n# 保留 B\n{other}"
                      "[extras]\nvalue = 123\n").replace("\n", "\r\n").encode("utf-8-sig"))
    folder = tmp_path / "同步 目录 📚 #1"
    set_default_export_dir(folder)
    set_publish("a", True)
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf") and b"\r" not in raw
    assert default_export_dir(raw) == folder
    assert "'publish' = true  # 开关" in raw.decode()
    assert "# 保留\nother = [1, 2]" in raw.decode()
    unregister_project("a")
    text = path.read_bytes().decode()
    assert "# 保留 B\n" + other in text
    data = tomllib.loads(text)
    assert list(data["projects"]) == ["b"] and data["extras"]["value"] == 123
    assert data["defaults"]["other"] == [1, 2]
    with pytest.raises(ConfigError, match="未登记"):
        unregister_project("a")
    assert path.read_bytes().decode() == text


def test_new_defaults_and_missing_fields(tmp_path):
    path = tmp_path / "nested/other.toml"
    set_default_export_dir(tmp_path, path)
    assert default_export_dir(path.read_bytes()) == tmp_path
    path.write_bytes(b"[defaults]\nflag = false\n[projects.demo]")
    set_default_export_dir(tmp_path, path)
    set_publish("demo", True, path)
    assert tomllib.loads(path.read_text()) == {
        "defaults": {"flag": False, "export_dir": str(tmp_path)}, "projects": {"demo": {"publish": True}}}
    unregister_project("demo", path)
    assert "projects" not in tomllib.loads(path.read_text())
    assert not config_path().exists()


def test_ambiguous_config_is_not_rewritten(tmp_path):
    path = tmp_path / "other.toml"
    data = b'projects = {demo = {publish = false}}\n'
    path.write_bytes(data)
    for update in (lambda: unregister_project("demo", path), lambda: set_publish("demo", True, path)):
        with pytest.raises(ConfigError):
            update()
        assert path.read_bytes() == data


def test_collision_no_partial_write(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    enroll_project(inspect_project(a), "sample", enabled=False, folder=None)
    old = config_path().read_bytes()
    with pytest.raises(ConfigError, match="已登记"):
        enroll_project(inspect_project(b), "sample", enabled=True, folder=tmp_path)
    assert not list(b.iterdir()) and old == config_path().read_bytes()


def test_stale_management_does_not_remove_changed_entry(tmp_path):
    entry = enroll_project(inspect_project(tmp_path), "demo", enabled=False, folder=None)
    set_publish("demo", True)
    with pytest.raises(ConfigError, match="已变化"):
        unregister_project("demo", expected=entry)
    assert registered_projects(config_path().read_bytes())[0].publish


def test_missing_state_does_not_export_empty_snapshot(tmp_path):
    (tmp_path / ".ai").mkdir()
    (tmp_path / ".ai/memcourier.toml").write_bytes(Project("demo").serialize())
    old = tmp_path / "demo.snapshot.txt"
    old.write_bytes(b"old")
    entry = enroll_project(inspect_project(tmp_path), "demo", enabled=True, folder=tmp_path)
    with pytest.raises(ConfigError, match="恢复原文件"):
        finish_enrollment(entry, tmp_path)
    assert old.read_bytes() == b"old"
    assert not (tmp_path / ".ai/STATE.md").exists() and not (tmp_path / "AGENTS.md").exists()


def test_registration_rollback(tmp_path, monkeypatch):
    from memcourier.initialize import Change
    original = Change.write
    def fail_config(change):
        if change.path == config_path():
            raise PermissionError
        original(change)
    monkeypatch.setattr(Change, "write", fail_config)
    with pytest.raises(PermissionError):
        enroll_project(inspect_project(tmp_path), "demo", enabled=True, folder=tmp_path)
    assert not config_path().exists() and not (tmp_path / "AGENTS.md").exists()
    assert not list((tmp_path / ".ai").iterdir())
