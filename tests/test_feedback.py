"""Isolated bubble, fonts and audio tests. No physical playback, even on Windows."""

import os
from pathlib import Path
import shutil
from unittest.mock import Mock
import wave

import pytest

pytest.importorskip("PySide6")
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from test_pet import app, isolated, patch, pet, project, wait_for
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QFontDatabase, QImage, QPainter
from PySide6.QtWidgets import QApplication

from memcourier.pet import fonts, sound
from memcourier.pet.config import Preferences, preferences_path, volume_level
from memcourier.pet.settings_dialog import SettingsDialog


def test_upgrade_old_file(isolated):
    file = preferences_path()
    file.parent.mkdir(parents=True)
    file.write_bytes(b'x = -1600\ny = 82\nsize_px = 174\nskin = "heterochromia"\nopacity = 0.58')
    old = file.read_bytes()
    p = Preferences.load()
    assert (p.x, p.y, p.size_px, p.skin, p.opacity) == (-1600, 82, 174, "heterochromia", .58)
    assert p.sound_enabled and p.sound_volume == .7
    assert p.bubble_font_family == "" and p.bubble_font_size == 13
    assert file.read_bytes() == old
    p.sound_enabled, p.sound_volume = False, 0.33
    p.bubble_font_family, p.bubble_font_size = "猫啃珠圆体", 16
    p.save()
    assert Preferences.load() == p


def test_invalid_individual_fields(isolated):
    file = isolated / "pet.toml"
    file.write_text('sound_volume = nan\nsound_enabled = "maybe"\nbubble_font_size = true\n'
                    'bubble_font_family = 13\nsize_px = 155', encoding="utf-8")
    assert Preferences.load(file) == Preferences(size_px=155)


@pytest.mark.parametrize(("raw", "level"), [(-1, 0.), (12, 1.), (.33, .33), (0, 0.),
                                             (True, .7), (float("nan"), .7), (None, .7)])
def test_volume(raw, level):
    assert volume_level(raw) == level


def test_font_chain_and_missing_family(app, monkeypatch):
    families = ["Microsoft YaHei UI", "幼圆", "Other", "LXGW WenKai"]
    monkeypatch.setattr(QFontDatabase, "families", lambda: families)
    assert fonts.bubble_font("gone", 15).families()[0] == "幼圆"
    assert fonts.bubble_font("Other", 14).families()[:2] == ["Other", "幼圆"]
    assert fonts.bubble_font("", 12).pointSize() == 12
    families.clear()
    assert fonts.bubble_font("absent", 13).pointSize() == 13


def test_default_font_fallback_order(app, monkeypatch):
    families = ["Microsoft YaHei UI", "YouYuan", "LXGW WenKai"]
    monkeypatch.setattr(QFontDatabase, "families", lambda: families)
    assert fonts.bubble_font("", 13).families()[:2] == ["YouYuan", "Microsoft YaHei UI"]
    families.remove("YouYuan")
    assert fonts.bubble_font("", 13).families()[0] == "Microsoft YaHei UI"
    families.remove("Microsoft YaHei UI")
    default = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    assert fonts.bubble_font("", 13).families() == default.families()


def test_register_font_directory(app, isolated, monkeypatch):
    folder = preferences_path().parent / "fonts"
    assert fonts.register_fonts() == [] and not folder.exists()
    folder.mkdir(parents=True)
    (folder / "ignore.txt").write_bytes(b"not a font")
    for name in ("bad.otf", "round.TTF", "broken.ttf"):
        (folder / name).write_bytes(b"bad")
    assert fonts.register_fonts() == []
    add = Mock(side_effect=[-1, RuntimeError("invalid font"), 4])
    monkeypatch.setattr(QFontDatabase, "addApplicationFont", add)
    monkeypatch.setattr(QFontDatabase, "applicationFontFamilies", lambda _: ["Custom"])
    assert fonts.register_fonts() == ["Custom"]
    assert add.call_count == 3


def test_local_round_font(app, isolated):
    font = Path(os.environ.get("SystemRoot", "")) / "Fonts/SIMYOU.TTF"
    if not font.exists():
        pytest.skip("YouYuan not installed")
    folder = preferences_path().parent / "fonts"
    folder.mkdir(parents=True)
    shutil.copyfile(font, folder / "用户 圆体.TTF")
    assert fonts.register_fonts()
    assert fonts.bubble_font("", 13).families()[0] in ("YouYuan", "幼圆")


def luminance(c):
    channels = [c.redF(), c.greenF(), c.blueF()]
    r, g, b = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return .2126*r + .7152*g + .0722*b


@pytest.mark.parametrize("kind", ["normal", "success", "warning"])
@pytest.mark.parametrize("background", ["#080817", "#FFFFFF"])
def test_rendered_contrast_and_fill(pet, app, kind, background):
    pet.notify("小 Gemini 来啦！", warning=kind == "warning", success=kind == "success")
    app.processEvents()
    b = pet.bubble
    pic = b.grab().toImage()
    d = pic.devicePixelRatio()
    assert pic.pixelColor(0, 0).alpha() == 0
    assert pic.pixelColor(round(25*d), round(17*d)).alpha() >= 240
    target = QImage(pic.size(), QImage.Format_ARGB32_Premultiplied)
    target.setDevicePixelRatio(d)
    target.fill(QColor(background))
    with QPainter(target) as painter:
        painter.drawImage(0, 0, pic)
    paper = target.pixelColor(round(25*d), round(17*d))
    assert luminance(paper) > .8
    # Only sample the interior text region, excluding icon, outline and shadows.
    ink = min(luminance(target.pixelColor(x, y))
              for y in range(round(20*d), round((b.height()-31)*d))
              for x in range(round(49*d), round((b.width()-23)*d)))
    assert (luminance(paper)+.05)/(ink+.05) > 5


@pytest.mark.parametrize("edge", ["left", "right", "center"])
def test_tail_follows_pet_and_flips_at_top(pet, app, edge):
    area = pet.screen().availableGeometry()
    x = {"left": area.left(), "right": area.right()-pet.width()+1,
         "center": area.center().x()-pet.width()//2}[edge]
    for y in [area.top(), area.bottom()-pet.height()+1]:
        pet.move(x, y)
        pet.notify("复制 Gemini 的 JSON 后，点我即可预览。")
        app.processEvents()
        b = pet.bubble
        assert b.above == (y != area.top())
        assert area.contains(b.geometry())
        assert b.tip + b.x() == pet.x() + pet.width()//2
        img = b.grab().toImage()
        d = img.devicePixelRatio()
        tail_y = b.height()-15 if b.above else 15
        assert img.pixelColor(round(b.tip*d), round(tail_y*d)).alpha() > 200


def test_settings_instant_preview_and_test_button(pet, app):
    player = Mock()
    dlg = SettingsDialog(pet.prefs, player)
    dlg.tabs.setCurrentIndex(1)
    dlg.show()
    dlg.points.setValue(17)
    dlg.family.setCurrentIndex(1)
    dlg.volume.setValue(43)
    app.processEvents()
    assert dlg.sample.sample_font.pointSize() == 17
    assert dlg.sample.sample_font.families()[0] == dlg.family.currentData()
    assert dlg.preferences().sound_volume == .43 and dlg.preferences().bubble_font_size == 17
    assert not dlg.sample.grab().isNull()
    dlg.listen.click()
    player.play.assert_called_once_with("poke", enabled=True, volume=.43)
    dlg.enabled.setChecked(False)
    assert not dlg.listen.isEnabled() and not dlg.volume.isEnabled()
    dlg.reject()
    assert pet.prefs.sound_volume == .7 and pet.prefs.bubble_font_size == 13


def test_offscreen_no_audio(app):
    player = sound.SoundPlayer()
    assert not player.effects
    for event in sound.FILES:
        player.play(event)
    assert not player.release.isActive()


def test_wav_assets():
    for name in sound.FILES.values():
        with wave.open(str(sound.SOUNDS / name)) as audio:
            assert audio.getframerate() == 44100
            assert audio.getnchannels() == 1 and 0 < audio.getnframes() < 44100


def test_audio_supersedes_previous_click(app):
    player = sound.SoundPlayer()
    player.effects = {key: Mock() for key in sound.FILES}
    player.play("poke", enabled=False)
    player.play("poke", volume=0)
    player.effects["poke"].play.assert_not_called()
    player.play("poke", volume=20)
    player.effects["poke"].setVolume.assert_called_once_with(1.0)
    assert player.release.isActive()
    player.play("poke")
    player.play("success")
    assert not player.release.isActive()
    player.effects["poke"].stop.assert_called()
    player.effects["release"].play.assert_not_called()
    player.effects["success"].play.assert_called_once()
    player.play("alert")
    player.effects["alert"].play.assert_called_once()
    player.stop()
    assert player.current is None


def test_release_and_backend_failure(app):
    player = sound.SoundPlayer()
    player.effects = {key: Mock() for key in sound.FILES}
    player.play("poke")
    wait_for(app, lambda: player.effects["release"].play.called)
    player.effects["release"].stop.side_effect = RuntimeError("device gone")
    player.effects["alert"].play.side_effect = OSError("unplugged")
    player.play("alert")
    assert player.current is None
    player.effects["success"].isLoaded.return_value = False
    player.play("success")
    player.effects["success"].play.assert_not_called()


def test_mute_menu_persists(pet):
    def mute():
        menu = QApplication.activePopupWidget()
        action = next(item for item in menu.actions() if item.text() == "静音")
        action.trigger()
        menu.close()
    QTimer.singleShot(1, mute)
    pet.menu(pet.pos())
    assert not Preferences.load().sound_enabled
    pet.mute(False)
    assert Preferences.load().sound_enabled


def test_gesture_alert_commit_and_export(pet, project, app):
    root, drive = project
    played = []
    pet.sound.play = lambda event, **kwargs: played.append(event)
    for _ in range(3):
        pet.clicked()
    assert played == ["poke", "poke", "success"]
    pet.open_dialog(patch(root, base_revision="000000000000"))
    pet.open_dialog(patch(root, summary="password=example-test-only"))
    assert played[-2:] == ["alert", "alert"]
    pet.open_dialog(patch(root))
    assert len(played) == 5  # normal preview stays silent
    pet.dialog.confirm.click()
    wait_for(app, lambda: not pet.dialog.jobs.busy)
    assert played[-1] == "success" and not list(drive.iterdir())
    pet.dialog.export_button.click()
    wait_for(app, lambda: not pet.dialog.jobs.busy)
    assert played[-2:] == ["success", "success"]
    assert (drive / "demo.snapshot.txt").exists()
