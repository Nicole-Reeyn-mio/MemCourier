"""Offscreen project workflows. Block external applications and the clipboard."""

import os
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFileDialog, QMessageBox

from test_pet import app, isolated, pet, project, wait_for
from memcourier.config import Project, config_path
from memcourier.projects import load_gemini_skill_template
from memcourier.registry import default_export_dir, registered_projects, set_default_export_dir
from memcourier.pet import projects
from memcourier.pet.enroll_dialog import EnrollDialog
from memcourier.pet.manage_dialog import ManageDialog
from memcourier.snapshot import Snapshot


@pytest.fixture(autouse=True)
def guard(monkeypatch, isolated):
    opened = Mock(return_value=True)
    monkeypatch.setattr(projects, "_system_open", opened)
    monkeypatch.setattr(QGuiApplication, "clipboard", Mock(side_effect=AssertionError("clipboard")))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", Mock(side_effect=AssertionError("browser")))
    return opened


@pytest.fixture
def wizard(app, pet):
    dlg = EnrollDialog(pet, write_clipboard=Mock())
    dlg.show()
    app.processEvents()
    yield dlg
    wait_for(app, lambda: not pet.jobs.busy)
    dlg.close()
    dlg.deleteLater()


def submit(dlg, app):
    assert dlg.submit.isEnabled()
    dlg.submit.click()
    assert dlg.pet.frame == "eat" and dlg.pet.jobs.busy
    dlg.reject()
    assert dlg.isVisible()
    wait_for(app, lambda: not dlg.pet.jobs.busy)


def test_first_use(wizard, pet, isolated, app, guard, monkeypatch):
    root = isolated / "第一个 Notes_Demo 🚀"
    folder = isolated / "模拟 Drive 📌"
    root.mkdir()
    folder.mkdir()
    sounds = Mock()
    monkeypatch.setattr(pet, "play", sounds)
    wizard.root.setText(f'"{root}"')
    assert wizard.name.text() == "notes-demo" and wizard.publish.isChecked()
    assert not wizard.submit.isEnabled() and "同步文件夹" in wizard.drive_hint.text()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(folder))
    wizard.change.click()
    assert not config_path().exists()
    submit(wizard, app)
    assert pet.frame == "grin" and projects.names() == ["notes-demo"]
    sounds.assert_called_once_with("success")
    target = folder / "notes-demo.snapshot.txt"
    receipt = wizard.receipt
    assert receipt.target == target and receipt.revision == Snapshot.load(root).revision
    assert f"revision: {receipt.revision}" in target.read_text(encoding="utf-8")
    assert (root / "AGENTS.md").exists()
    assert default_export_dir(config_path().read_bytes()) == folder
    assert registered_projects(config_path().read_bytes())[0].publish
    wizard.copy.click()
    wizard.write_clipboard.assert_called_once_with(load_gemini_skill_template())
    assert "已复制" in wizard.notice.text()
    wizard.open_drive.click()
    wizard.open_project.click()
    assert [call.args[0] for call in guard.call_args_list] == [folder, root]
    wizard.submit.click()
    assert pet.frame == "idle" and not wizard.isVisible()


def test_local_only(wizard, isolated, app):
    root = isolated / "中文"
    root.mkdir()
    wizard.root.setText(str(root))
    wizard.publish.click()
    assert wizard.name.text() == "project-1" and not wizard.folder.isVisible()
    assert wizard.submit.text() == "仅初始化本地项目"
    submit(wizard, app)
    assert wizard.receipt.target is None and not wizard.open_drive.isEnabled()
    assert default_export_dir(config_path().read_bytes()) is None
    assert not registered_projects(config_path().read_bytes())[0].publish


@pytest.mark.parametrize("settings", [True, False])
def test_existing_memory(wizard, isolated, app, settings):
    root = isolated / "Local"
    (root / ".ai").mkdir(parents=True)
    state = root / ".ai/STATE.md"
    state.write_bytes("已确认\r\n已有中文记忆 ✨".encode("utf-8-sig"))
    rules = root / "AGENTS.md"
    rules.write_bytes(b"user rules\r\n<!-- memcourier:begin -->")
    before = state.read_bytes(), rules.read_bytes()
    if settings:
        (root / ".ai/memcourier.toml").write_bytes(Project("kept").serialize())
    wizard.root.setText(str(root))
    wizard.folder.setText(str(isolated))
    name = "kept" if settings else "local"
    assert wizard.name.text() == name and wizard.name.isReadOnly() == settings
    assert "保留现有记忆" in wizard.detected.text()
    assert wizard.submit.text() == "登记项目并生成快照"
    submit(wizard, app)
    assert wizard.receipt.entry.name == name
    assert "已有中文记忆" in wizard.receipt.target.read_text(encoding="utf-8")
    assert (state.read_bytes(), rules.read_bytes()) == before


def test_privacy_retry(wizard, isolated, pet, app, monkeypatch):
    root = isolated / "demo"
    (root / ".ai").mkdir(parents=True)
    state = root / ".ai/STATE.md"
    state.write_bytes(b"title\npassword=fake-sensitive-value")
    target = isolated / "demo.snapshot.txt"
    target.write_bytes(b"older")
    sounds = Mock()
    monkeypatch.setattr(pet, "play", sounds)
    wizard.root.setText(str(root))
    wizard.folder.setText(str(isolated))
    submit(wizard, app)
    assert pet.frame == "wait" and wizard.alert.isVisible()
    sounds.assert_called_once_with("alert")
    assert "第 2 行" in wizard.alert.text() and "password=***" in wizard.alert.text()
    assert "fake-sensitive-value" not in wizard.alert.text()
    assert projects.names() == ["demo"] and target.read_bytes() == b"older"
    assert wizard.submit.isEnabled() and wizard.root.isReadOnly()
    state.write_bytes(b"safe")
    submit(wizard, app)
    assert target.read_bytes().endswith(b"safe") and wizard.receipt.target == target
    assert projects.names() == ["demo"] and pet.frame == "grin"


def test_default_override_and_collision(project, wizard, isolated, app):
    _, folder = project
    root = isolated / "demo"
    root.mkdir()
    wizard.root.setText(str(root))
    assert wizard.folder.isReadOnly() and wizard.folder.text() == str(folder)
    assert not wizard.submit.isEnabled() and "已登记" in wizard.validity.text()
    wizard.name.setText("BAD NAME")
    assert not wizard.submit.isEnabled() and "小写" in wizard.validity.text()
    wizard.name.setText("test")
    wizard.change.click()
    assert not wizard.folder.isReadOnly()
    wizard.folder.setText(str(isolated))
    submit(wizard, app)
    assert not list(folder.iterdir()) and wizard.receipt.target == isolated / "test.snapshot.txt"
    assert default_export_dir(config_path().read_bytes()) == isolated


def test_invalid_drive_retry(wizard, isolated, app):
    root = isolated / "sample"
    root.mkdir()
    wizard.root.setText(str(root))
    wizard.folder.setText(str(isolated / "absent"))
    submit(wizard, app)
    assert wizard.alert.isVisible() and wizard.pet.frame == "wait"
    assert not config_path().exists() and not list(root.iterdir())
    wizard.folder.setText(str(isolated))
    submit(wizard, app)
    assert wizard.receipt.target.exists()


def test_change_between_validation_and_submit(wizard, isolated, app):
    root = isolated / "sample"
    root.mkdir()
    wizard.root.setText(str(root))
    wizard.publish.click()
    (root / ".ai").mkdir()
    (root / ".ai/STATE.md").write_bytes(b"original")
    submit(wizard, app)
    assert "已变化" in wizard.alert.text() and not config_path().exists()
    assert not (root / "AGENTS.md").exists()


def test_external_default_change(wizard, isolated, app):
    root = isolated / "demo"
    root.mkdir()
    wizard.root.setText(str(root))
    wizard.folder.setText(str(isolated))
    other = isolated / "different"
    other.mkdir()
    set_default_export_dir(other)
    submit(wizard, app)
    assert "配置已变化" in wizard.alert.text() and wizard.folder.text() == str(other)
    assert default_export_dir(config_path().read_bytes()) == other
    assert not list(root.iterdir()) and not list(other.iterdir())


def test_dialog_rendering(wizard, pet, app, isolated):
    wizard.root.setText(str(isolated))
    wizard.folder.setText(str(isolated))
    manager = ManageDialog(pet)
    manager.show()
    app.processEvents()
    for dialog, action in [(wizard, wizard.submit), (manager, manager.remove)]:
        pixmap = dialog.grab()
        assert not pixmap.isNull()
        assert pixmap.width() == pytest.approx(dialog.width() * dialog.devicePixelRatioF(), abs=1)
        assert dialog.rect().contains(action.mapTo(dialog, action.rect().bottomRight()))
    manager.close()


def test_context_menu_paths_and_missing(pet, project, guard):
    root, _ = project
    menu = pet.build_menu()
    actions = {a.text(): a for a in menu.actions()}
    assert "接入新项目…" in actions and "管理已登记项目…" in actions
    sub = actions["项目快捷操作"].menu().actions()[0].menu()
    items = {a.text(): a for a in sub.actions()}
    items["打开项目目录"].trigger()
    items["打开 STATE.md"].trigger()
    state = root / ".ai/STATE.md"
    assert [call.args[0] for call in guard.call_args_list] == [root, state]
    state.unlink()
    items["打开 STATE.md"].trigger()
    assert "STATE.md" in pet.bubble.text() and pet.frame == "wait"
    root.rename(root.with_name("moved"))
    items["打开项目目录"].trigger()
    assert "移动" in pet.bubble.text() and guard.call_count == 2


def test_manage_and_confirm(pet, project, monkeypatch, guard):
    root, folder = project
    projects.export("demo")
    state = root / ".ai/STATE.md"
    target = folder / "demo.snapshot.txt"
    originals = state.read_bytes(), target.read_bytes()
    dlg = ManageDialog(pet)
    dlg.show()
    assert dlg.selected().name == "demo" and dlg.selected().publish
    dlg.open_button.click()
    assert guard.call_count == 1
    dlg.toggle.click()
    assert not dlg.selected().publish and "关闭" in projects.status("demo")
    dlg.toggle.click()
    assert dlg.selected().publish
    confirm = Mock(side_effect=[QMessageBox.No, QMessageBox.Yes])
    monkeypatch.setattr(QMessageBox, "question", confirm)
    dlg.remove.click()
    assert "不会删除" in confirm.call_args.args[2] and projects.names() == ["demo"]
    dlg.remove.click()
    assert projects.names() == [] and not dlg.toggle.isEnabled()
    assert (state.read_bytes(), target.read_bytes()) == originals
    assert (root / ".ai/memcourier.toml").exists() and (root / "AGENTS.md").exists()
    dlg.close()


def test_manager_marks_missing_directory(pet, project, guard):
    root, _ = project
    root.rename(root.with_name("moved"))
    dlg = ManageDialog(pet)
    assert dlg.table.item(0, 3).text() == "路径失效"
    dlg.open_button.click()
    assert "移动" in dlg.notice.text() and not guard.called
    dlg.close()
