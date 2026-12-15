"""Use full-resolution frames, including on high-DPI displays."""

from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QTransform

from ..resources import resource_path

FRAMES = ("idle", "eat", "grin", "wait", "xd")
SKINS = {"purple": "经典紫瞳", "heterochromia": "粉金异瞳", "custom": "本地自定义"}
ASSETS = resource_path("pet", "assets", "skins")


def star(frame: str) -> QPixmap:
    image = QPixmap(360, 360)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(3.6, 3.6)
        path = QPainterPath()
        path.moveTo(46, 8)
        for _ in range(4):
            path.quadTo(50, -2, 54, 8)
            path.cubicTo(61, 34, 66, 39, 92, 46)
            path = QTransform().translate(50, 50).rotate(-90).translate(-50, -50).map(path)
        p.setPen(QPen(QColor("#5a439b"), 2))
        p.setBrush(QColor("#cfbcff"))
        p.drawPath(path)
        p.setPen(QPen(QColor("#422d75"), 2.8, Qt.SolidLine, Qt.RoundCap))
        for x in (39, 61):
            if frame in ("xd", "wait"):
                offset = 3 if x == 39 else -3
                p.drawLine(x - offset, 46, x + offset, 49)
                p.drawLine(x - offset, 52, x + offset, 49)
            else:
                p.drawLine(x, 46, x, 50)
        if frame in ("eat", "wait"):
            p.drawEllipse(QRectF(48, 52, 4, 5))
        else:
            p.drawArc(QRectF(44, 49, 12, 12 if frame == "grin" else 8), 200*16, 140*16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fa95bd"))
        for x in (34, 66):
            p.drawEllipse(QRectF(x-4, 54, 8, 3))
    return image


def load_frames(skin: str, custom: Path) -> tuple[dict[str, QPixmap], list[str]]:
    folder = custom if skin == "custom" else ASSETS / skin
    frames, missing = {}, []
    for frame in FRAMES:
        image = QPixmap(str(folder / f"{frame}.png"), "PNG")
        if image.isNull():
            missing.append(frame)
            image = star(frame)
        frames[frame] = image
    return frames, missing
