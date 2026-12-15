"""Optional native smoke check. Uses an isolated profile and an in-memory clipboard."""
import json
import os
from pathlib import Path
import tempfile
import time
import traceback
import wave

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest

from . import fonts
from .enroll_dialog import EnrollDialog
from .skins import FRAMES
from .sound import FILES, SOUNDS
from .widget import Pet


def _wait(condition, timeout=5000):
    deadline = time.monotonic() + timeout / 1000
    while not condition():
        if time.monotonic() > deadline:
            raise TimeoutError("Qt operation timed out")
        QTest.qWait(10)


def _check(pet, home, report):
    pet.show()
    QTest.qWait(350)
    report["frames"] = {}
    for skin in ("purple", "heterochromia"):
        pet.choose_skin(skin)
        assert not pet.missing
        for name in FRAMES:
            pet.set_frame(name)
            assert not pet.frames[name].isNull() and not pet.grab().isNull()
        report["frames"][skin] = list(FRAMES)

    report["font"] = fonts.bubble_font("", 13).family()
    # Exercise missing-font branches without changing installed fonts.
    system = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family()
    original = fonts.ROUND_FAMILIES
    try:
        for choices, expected in [(("Microsoft YaHei UI",), "Microsoft YaHei UI"), ((), system)]:
            fonts.ROUND_FAMILIES = choices
            selected = fonts.bubble_font("missing-test-family", 13).family()
            assert selected == (expected if expected in QFontDatabase.families() else system)
            report.setdefault("fallback", []).append(selected)
    finally:
        fonts.ROUND_FAMILIES = original

    report["audio"] = {}
    for key, filename in FILES.items():
        with wave.open(str(SOUNDS / filename)) as wav:
            assert wav.getnframes() > 0
        effect = pet.sound.effects.get(key)
        if effect is None:
            report["audio"][filename] = "no audio device/backend"
            continue
        _wait(effect.isLoaded)
        QTest.qWait(350)
        start = time.time()
        effect.setVolume(0.45)
        effect.play()
        _wait(effect.isPlaying)
        _wait(lambda: not effect.isPlaying())
        report["audio"][filename] = [start, time.time()]

    left = Qt.LeftButton
    QTest.mouseClick(pet, left)
    assert pet.frame == "xd" and pet.bubble.isVisible()
    for _ in range(2):
        QTest.qWait(550)
        QTest.mouseClick(pet, left)
    assert pet.frame == "grin"
    QTest.mouseDClick(pet, left)
    assert pet.dialog.isVisible()
    pet.dialog.close()
    position = pet.pos()
    QTest.mousePress(pet, left, pos=QPoint(90, 90))
    QTest.mouseMove(pet, QPoint(15, 15))
    QTest.mouseRelease(pet, left, pos=QPoint(15, 15))
    QTest.qWait(300)
    assert pet.pos() != position
    report["gestures"] = ["click", "triple", "double", "drag"]
    report["tray"] = False
    if pet.tray and pet.tray.isVisible():
        actions = pet.tray.contextMenu().actions()
        actions[0].trigger()
        assert not pet.isVisible()
        actions[0].trigger()
        assert pet.isVisible()
        report["tray"] = [a.text() for a in actions if a.text()]

    copied = []
    wizard = EnrollDialog(pet, write_clipboard=copied.append)
    root, drive = home / "demo-app", home / "AI-Sync"
    root.mkdir()
    drive.mkdir()
    wizard.show()
    wizard.root.setText(str(root))
    wizard.folder.setText(str(drive))
    wizard.submit.click()
    _wait(lambda: not pet.jobs.busy)
    assert wizard.receipt and (drive / "demo-app.snapshot.txt").is_file()
    QTest.qWait(250)
    wizard.copy.click()
    assert "MemCourier" in copied[0] and "base_revision" in copied[0]
    report["enroll_and_skill"] = True
    wizard.close()


def run():
    report = {}
    with Path("memcourier-check.json").open("x", encoding="utf-8") as output:
        try:
            with tempfile.TemporaryDirectory() as folder:
                os.environ.update(HOME=folder, USERPROFILE=folder)
                assert Path.home() == Path(folder)
                pet = Pet(read_clipboard=lambda: "")
                try:
                    _check(pet, Path(folder), report)
                finally:
                    pet.shutdown()
                    pet.close()
            report["ok"] = True
        except Exception:
            report["error"] = traceback.format_exc()
        json.dump(report, output, ensure_ascii=False, indent=2)
    return 0 if report.get("ok") else 1
