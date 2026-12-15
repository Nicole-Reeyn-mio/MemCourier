"""Render the real widgets over a dark desktop sample. No native clipboard or sound."""

import os
from pathlib import Path
import random
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1.5"
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFontDatabase, QImage, QLinearGradient, QPainter
from PySide6.QtWidgets import QApplication

from memcourier.pet.settings_dialog import SettingsDialog
from memcourier.pet.widget import Pet


def render():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    if os.name == "nt":
        for name in ("msyh.ttc", "msyhbd.ttc", "SIMYOU.TTF"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["SystemRoot"]) / "Fonts" / name))
    pet = Pet(read_clipboard=lambda: "", tray=False)
    pet.prefs.breathe = False
    pet.prefs.size_px = 150
    pet.show()
    image = QImage(1530, 396, QImage.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(1.5)
    gradient = QLinearGradient(0, 0, 1020, 264)
    gradient.setColorAt(0, QColor("#121124"))
    gradient.setColorAt(.52, QColor("#292348"))
    gradient.setColorAt(1, QColor("#091424"))
    with QPainter(image) as p:
        p.fillRect(0, 0, 1020, 264, gradient)
        p.setRenderHint(QPainter.Antialiasing)
        rng = random.Random(41)
        p.setPen(Qt.NoPen)
        for _ in range(120):
            r = rng.uniform(.3, 1.2)
            p.setBrush(QColor(212, 210, 255, rng.randint(45, 145)))
            p.drawEllipse(QPointF(rng.randrange(1020), rng.randrange(264)), r, r)
        for x, edge, frame, message in [
            (0, "left-bottom", "xd", "摸摸头，今天也辛苦啦！"),
            (435, "bottom", "grin", "本地回写成功"),
            (870, "right-bottom", "wait", "版本冲突，请先核对最新进度。"),
        ]:
            pet.prefs.skin = "heterochromia" if frame == "grin" else "purple"
            pet.prefs.edge = edge
            pet.prefs.x, pet.prefs.y = pet.screen().availableGeometry().center().toTuple()
            pet.refresh()
            pet.set_frame(frame)
            pet.notify(message, warning=frame == "wait", success=frame == "grin")
            app.processEvents()
            bubble = pet.bubble
            p.drawPixmap(x, 114, pet.grab())
            p.drawPixmap(x + bubble.x() - pet.x(), 114 + bubble.y() - pet.y(), bubble.grab())
    folder = Path(__file__).resolve().parents[1] / "docs"
    folder.mkdir(exist_ok=True)
    assert image.save(str(folder / "pet-bubbles-dark.png"))
    settings = SettingsDialog(pet.prefs, pet.sound)
    settings.tabs.setCurrentIndex(1)
    settings.show()
    app.processEvents()
    assert settings.grab().save(str(folder / "pet-feedback.png"))
    settings.close()
    pet.shutdown()
    pet.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        os.environ["HOME"] = os.environ["USERPROFILE"] = home
        render()
