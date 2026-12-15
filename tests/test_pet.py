"""Qt integration without a real desktop, registration, clipboard, or sync folder."""

import json
import os
from pathlib import Path
import shutil
import time
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from memcourier import clipboard
from memcourier.config import config_path
from memcourier.initialize import initialize
from memcourier.pet import projects, skins
from memcourier.pet.apply_dialog import looks_like_patch
from memcourier.pet.config import Preferences, preferences_path
from memcourier.pet.settings_dialog import SettingsDialog
from memcourier.pet.widget import Pet, placement
from memcourier.snapshot import Snapshot


@pytest.fixture(scope="module")
def app():
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    if os.name == "nt":
        for name in ("msyh.ttc", "msyhbd.ttc", "consola.ttf"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["SystemRoot"])/"Fonts"/name))
    return app


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    for key in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(key, str(home))
    monkeypatch.chdir(tmp_path)
    assert config_path() == home / ".config/memcourier/config.toml"
    for attr in ("read_text", "write_text"):
        monkeypatch.setattr(clipboard, attr, Mock(side_effect=AssertionError("system clipboard access")))
    return tmp_path


@pytest.fixture
def project(isolated):
    root = isolated / "测试 项目 📎"
    root.mkdir()
    initialize(root, config_path(), "demo")
    target = isolated / "模拟 Drive"
    target.mkdir()
    config_path().write_bytes(
        config_path().read_bytes().replace(b"publish = false", b"publish = true")
        + f"\n[defaults]\nexport_dir = {json.dumps(str(target), ensure_ascii=False)}\n".encode())
    return root, target


def patch(root, **overrides):
    data = dict(schema_version=1, project="demo", base_revision=Snapshot.load(root).revision,
                summary="确认 <b>文本</b> 显示",
                operations=[dict(action="append", section="下一步", items=["完成验证 🎉"])])
    return json.dumps(data | overrides, ensure_ascii=False)


def wait_for(app, predicate):
    until = time.monotonic()+4
    while not predicate() and time.monotonic() < until:
        app.processEvents()
        time.sleep(.01)
    app.processEvents()
    assert predicate()


@pytest.fixture
def pet(app):
    pet = Pet(read_clipboard=lambda: "普通文字", tray=False)
    pet.show()
    app.processEvents()
    yield pet
    pet.shutdown()
    app.aboutToQuit.disconnect(pet.shutdown)
    if pet.dialog:
        pet.dialog.close()
        pet.dialog.deleteLater()
    pet.bubble.close()
    pet.bubble.deleteLater()
    pet.close()
    pet.deleteLater()
    QTest.qWait(5)


def test_prefs_independent_and_round_trip(project):
    before = config_path().read_bytes()
    prefs = Preferences(x=-131, y=44, edge="left", size_px=180, skin="custom",
                        custom_skin_dir=str(project[0]), topmost=False, opacity=.55,
                        snap=False, breathe=False, passthrough=False, recent="demo")
    prefs.save()
    assert preferences_path().name == "pet.toml"
    assert Preferences.load() == prefs
    assert config_path().read_bytes() == before
    assert not list(config_path().parent.glob("*.tmp"))


@pytest.mark.parametrize("data", [b"\xff", b"skin = [", b"opacity = nan\nsize_px = 500",
                                 b"x = false\nskin = 3\nbreathe = 2", b'skin="missing"'])
def test_safe_defaults(isolated, data):
    assert Preferences.load() == Preferences()
    file = isolated / "bad.toml"
    file.write_bytes(data)
    assert Preferences.load(file) == Preferences()


@pytest.mark.parametrize("skin", ["purple", "heterochromia"])
def test_all_bundled_frames(app, isolated, skin):
    frames, missing = skins.load_frames(skin, isolated)
    assert not missing and set(frames) == set(skins.FRAMES)
    assert all(p.hasAlphaChannel() and p.width() == p.height() == 360 for p in frames.values())


def test_custom_and_missing_frames(app, isolated):
    folder = Preferences().custom_path
    folder.mkdir(parents=True)
    for name in skins.FRAMES:
        shutil.copyfile(skins.ASSETS / "purple" / f"{name}.png", folder / f"{name}.png")
    assert not skins.load_frames("custom", folder)[1]
    (folder / "wait.png").unlink()
    (folder / "eat.png").write_bytes(b"bad")
    frames, missing = skins.load_frames("custom", folder)
    assert set(missing) == {"wait", "eat"}
    assert all(not pix.isNull() for pix in frames.values())
    image = frames["wait"].toImage()
    assert image.pixelColor(0, 0).alpha() == 0 and image.pixelColor(180, 180).alpha() == 255


@pytest.mark.parametrize(("value", "expected"), [
    ("", False), (" gewone 文本", False), ("[]", False), (" \ufeff  {invalid", True),
    ("```json\n{}\n```", True), (" { } ", True)
])
def test_smart_detection(value, expected):
    assert looks_like_patch(value) is expected


@pytest.mark.parametrize(("point", "enabled", "expect", "edge"), [
    ((-1910, 5), True, (-1920, 5), "left"),
    ((-132, 915), True, (-120, 920), "right-bottom"),
    ((-1500, 936), True, (-1500, 920), "bottom"),
    ((-1915, 30), False, (-1915, 30), ""),
    ((-2300, -100), False, (-1920, 0), ""),
    ((-1000, 100), True, (-1000, 100), ""),
])
def test_work_area(point, enabled, expect, edge):
    pos, anchor = placement(QPoint(*point), QRect(-1920, 0, 1920, 1040), 120, enabled)
    assert pos == QPoint(*expect) and anchor == edge


def test_skin_mirror_hide_and_preferences(pet):
    assert pet.clock.isActive()
    pet.prefs.edge = "left"
    pet.choose_skin("heterochromia")
    assert pet.mirrored and pet.x() == pet.screen().availableGeometry().left()
    assert not pet.grab().isNull()
    dialog = SettingsDialog(pet.prefs)
    dialog.size_px.setValue(156)
    dialog.opacity.setValue(66)
    dialog.checks["breathe"].setChecked(False)
    pet.prefs = dialog.preferences()
    pet.refresh()
    assert pet.width() == 156 and not pet.clock.isActive()
    assert pet.prefs.opacity == .66
    pet.toggle_pet()
    assert not pet.isVisible()
    pet.toggle_pet()
    assert pet.isVisible()


def test_mouse_drag_pokes_and_double_click(pet):
    QTest.mousePress(pet, Qt.LeftButton, pos=QPoint(50, 50))
    QTest.mouseMove(pet, QPoint(22, 22))
    QTest.mouseRelease(pet, Qt.LeftButton, pos=QPoint(22, 22))
    assert not pet.pokes and pet.dialog is None
    for expected in ("xd", "xd", "grin"):
        QTest.mouseClick(pet, Qt.LeftButton, pos=QPoint(50, 50))
        assert pet.frame == expected and pet.bubble.isVisible()
    QTest.mouseDClick(pet, Qt.LeftButton)
    assert pet.frame == "wait" and pet.dialog.isVisible()
    assert pet.dialog.editor.isVisible() and not pet.dialog.editor.toPlainText()
    assert not pet.dialog.confirm.isEnabled()
    pet.dialog.reject()
    assert pet.frame == "idle"


def test_hover_and_passthrough(pet, monkeypatch):
    from memcourier.pet import bubble
    pet.notify("短提示")
    b = pet.bubble
    assert b.windowFlags() & Qt.WindowTransparentForInput
    monkeypatch.setattr(bubble.QCursor, "pos", lambda: b.geometry().center())
    b.remaining = .1
    b.last -= 1
    b.tick()
    assert b.isVisible() and b.remaining == .1
    monkeypatch.setattr(bubble.QCursor, "pos", lambda: QPoint(-999, -999))
    b.last -= 1
    b.tick()
    assert not b.isVisible() and not b.timer.isActive()


def test_success_then_explicit_export(pet, project, app):
    root, drive = project
    original_config = config_path().read_bytes()
    pet.read_clipboard = lambda: patch(root)
    pet.clicked()
    dlg = pet.dialog
    assert pet.frame == "wait" and dlg.confirm.isEnabled()
    assert not dlg.editor.isVisible() and "完成验证" in dlg.diff.toPlainText()
    assert dlg.summary.text().startswith("确认 <b>") and "demo" == dlg.badge.text()
    assert not dlg.export_button.isVisible()
    dlg.confirm.click()
    assert pet.frame == "eat" and not dlg.confirm.isEnabled()
    wait_for(app, lambda: not dlg.jobs.busy)
    assert pet.frame == "grin" and dlg.export_button.isVisible()
    assert "已写入本地" in dlg.warning.text() and "backups" in dlg.warning.text()
    assert "完成验证 🎉" in Snapshot.load(root).body and not list(drive.iterdir())
    assert config_path().read_bytes() == original_config
    assert Preferences.load().recent == "demo"
    dlg.export_button.click()
    wait_for(app, lambda: not dlg.jobs.busy)
    assert (drive / "demo.snapshot.txt").read_text(encoding="utf-8").endswith(Snapshot.load(root).body)
    assert not dlg.export_button.isVisible()
    dlg.close()
    assert pet.frame == "idle" and dlg.plan is None


@pytest.mark.parametrize(("mode", "diagnosis"), [
    ("conflict", "版本冲突"), ("private", "凭据赋值"), ("unregistered", "未登记"),
    ("syntax", "JSON"), ("noop", "没有实际变更"),
])
def test_preview_blocked(pet, project, mode, diagnosis):
    root, drive = project
    inputs = dict(conflict=patch(root, base_revision="000000000000"),
                  private=patch(root, summary="secret=must-never-leak"),
                  unregistered=patch(root, project="other"), syntax="{ bad",
                  noop=patch(root, operations=[dict(section="下一步", action="replace", items=[])]))
    pet.read_clipboard = lambda: inputs[mode]
    pet.clicked()
    dlg = pet.dialog
    assert pet.frame == "wait" and not dlg.confirm.isEnabled()
    assert diagnosis in dlg.warning.text()
    assert "must-never-leak" not in dlg.warning.text()+dlg.editor.toPlainText()
    assert not (root / ".ai/backups").exists() and not list(drive.iterdir())


def test_edit_invalidates_plan_and_conflict_on_commit(pet, project, app):
    root, drive = project
    pet.open_dialog(patch(root))
    dlg = pet.dialog
    dlg.toggle.click()
    dlg.editor.insertPlainText(" ")
    assert not dlg.confirm.isEnabled() and dlg.plan is None
    dlg.retry.click()
    assert dlg.confirm.isEnabled()
    state = root / ".ai/STATE.md"
    external = state.read_bytes() + b"external"
    state.write_bytes(external)
    dlg.confirm.click()
    wait_for(app, lambda: not dlg.jobs.busy)
    assert pet.frame == "wait" and "版本冲突" in dlg.warning.text()
    assert not dlg.confirm.isEnabled() and not dlg.export_button.isVisible()
    assert state.read_bytes() == external and not list(drive.iterdir())


def test_disabled_publish_no_button(pet, project, app):
    root, drive = project
    file = config_path()
    file.write_bytes(file.read_bytes().replace(b"publish = true", b"publish = false"))
    pet.open_dialog(patch(root))
    pet.dialog.confirm.click()
    wait_for(app, lambda: not pet.dialog.jobs.busy)
    assert pet.frame == "grin" and not pet.dialog.export_button.isVisible()
    assert not list(drive.iterdir())


def test_quick_actions_privacy_and_manual_copy(pet, project, app, monkeypatch):
    root, drive = project
    copied = []
    monkeypatch.setattr(clipboard, "write_text", copied.append)
    assert projects.names() == ["demo"] and "not exported" in projects.status("demo")
    pet.project_action("demo", projects.copy)
    wait_for(app, lambda: not pet.jobs.busy)
    assert len(copied) == 1 and "project: demo" in copied[0]
    (root / ".ai/STATE.md").write_bytes(b"password=must-never-leak")
    for action in (projects.export, projects.copy):
        pet.project_action("demo", action)
        wait_for(app, lambda: not pet.jobs.busy)
        assert pet.frame == "wait" and "must-never-leak" not in pet.bubble.text()
    assert not list(drive.iterdir()) and len(copied) == 1


def test_context_menu_skin_and_dynamic_action(pet, project, app):
    def trigger():
        menu = QApplication.activePopupWidget()
        assert isinstance(menu, QMenu)
        skins_menu = menu.actions()[2].menu()
        skins_menu.actions()[1].trigger()
        menu.close()
    QTimer.singleShot(1, trigger)
    pet.menu(pet.pos())
    assert pet.prefs.skin == "heterochromia"


def test_json_reclick_uses_new_plan(pet, project):
    root, _ = project
    pet.open_dialog(patch(root))
    pet.read_clipboard = lambda: patch(root, summary="第二次确认")
    pet.clicked()
    assert pet.dialog.plan.summary == "第二次确认"
    pet.dialog.read_clipboard = lambda: patch(root, project="unknown")
    pet.dialog.reload.click()
    assert pet.dialog.plan is None and not pet.dialog.confirm.isEnabled()


def test_alert_and_removed_item_colors(pet, project):
    root, _ = project
    folder = root / ".ai"
    settings = folder / "memcourier.toml"
    settings.write_bytes(settings.read_bytes().replace(b"1500", b"10"))
    state = folder / "STATE.md"
    state.write_bytes(state.read_bytes().replace("## 下一步".encode(), "## 下一步\n- 旧任务".encode()))
    pet.open_dialog(patch(root, operations=[
        dict(section="下一步", action="replace", items=["新任务"])
    ]))
    assert "超过" in pet.dialog.warning.text() and pet.dialog.confirm.isEnabled()
    html = pet.dialog.diff.toHtml()
    assert "旧任务" in html and "新任务" in html
    assert "#a12445" in html and "#116542" in html


def test_reject_export_if_changed_since_commit(pet, project, app):
    root, drive = project
    pet.open_dialog(patch(root))
    pet.dialog.confirm.click()
    wait_for(app, lambda: not pet.dialog.jobs.busy)
    with (root / ".ai/STATE.md").open("ab") as f:
        f.write(b"external change")
    pet.dialog.export_button.click()
    wait_for(app, lambda: not pet.dialog.jobs.busy)
    assert "又有变化" in pet.dialog.warning.text() and not list(drive.iterdir())


def test_device_pixel_ratio(pet):
    ratio = pet.devicePixelRatioF()
    assert abs(pet.grab().width() - ratio * pet.prefs.size_px) <= 1
    assert pet.x() + pet.width() == pet.screen().availableGeometry().right() + 1
    assert pet.y() + pet.height() == pet.screen().availableGeometry().bottom() + 1
