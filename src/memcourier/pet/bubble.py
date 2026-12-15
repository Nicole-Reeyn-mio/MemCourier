"""Translucent, self-painted speech balloons in logical desktop coordinates."""

from math import ceil
from time import monotonic

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QCursor, QFontMetricsF, QPainter, QPainterPath,
                           QPen, QTextLayout, QTextOption)
from PySide6.QtWidgets import QLabel, QWidget

from .fonts import bubble_font

# Paper, ink, outline and small accent.
COLORS = {
    "normal": ("#FDFBFF", "#2E2447", "#C8B6FF", "#8D6CD5"),
    "warning": ("#FFF7FA", "#811E45", "#F0AEC5", "#C44773"),
    "success": ("#F5FFFC", "#184C47", "#9EDCCE", "#268675"),
}
PAD = 9
TAIL = 11
INSET = 16
ICON = 25


class Balloon:
    """Share the exact same line layout and painted outline with the settings preview."""

    def __init__(self, text, font, max_width, kind="normal", max_height=500):
        self.kind = kind
        self.font = font
        self.layouts = []
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        text_width = max(30, max_width - 2 * (PAD + INSET) - ICON)
        limit = max(30, max_height - 2 * PAD - TAIL - 24)
        y = widest = 0
        self.truncated = False
        metrics = QFontMetricsF(font)
        for para in text.split("\n"):
            layout = QTextLayout(para or " ", font)
            layout.setTextOption(option)
            layout.setCacheEnabled(True)
            layout.beginLayout()
            while True:
                line = layout.createLine()
                if not line.isValid():
                    break
                line.setLineWidth(text_width)
                if y and y + line.height() > limit:
                    # QTextLayout still draws the last line, so keep it outside the clip.
                    line.setPosition(QPointF(0, y + 12))
                    self.truncated = True
                    break
                line.setPosition(QPointF(0, y))
                widest = max(widest, line.naturalTextWidth())
                y += line.height() + 3
            layout.endLayout()
            self.layouts.append(layout)
            if self.truncated:
                break
        self.text_height = max(metrics.height(), y - 3)
        self.width = min(max_width, ceil(widest) + 2 * (PAD + INSET) + ICON + 2)
        self.height = ceil(self.text_height) + 2 * PAD + TAIL + 24

    def draw(self, painter, tip, above=True):
        painter.save()
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        paper, ink, border, accent = COLORS[self.kind]
        rect = QRectF(PAD, PAD if above else PAD + TAIL,
                      self.width - 2*PAD, self.height - 2*PAD - TAIL)
        outline = QPainterPath()
        outline.addRoundedRect(rect, 17, 17)
        cx = max(rect.left()+25, min(tip, rect.right()-25))
        side, direction = (rect.bottom(), 1) if above else (rect.top(), -1)
        tail = QPainterPath()
        tail.moveTo(cx-12, side-direction)
        tail.quadTo(cx-7, side+direction, cx-2, side+direction*9)
        tail.quadTo(cx, side+direction*12, cx+2, side+direction*9)
        tail.quadTo(cx+7, side+direction, cx+12, side-direction)
        tail.closeSubpath()
        outline = outline.united(tail)
        painter.setBrush(Qt.NoBrush)
        for width, alpha in ((12, 6), (8, 10), (5, 18)):
            painter.setPen(QPen(QColor(42, 25, 84, alpha), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPath(outline.translated(0, 2))
        fill = QColor(paper)
        fill.setAlpha(245)
        painter.setBrush(fill)
        painter.setPen(QPen(QColor(border), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(outline)

        painter.save()
        painter.translate(rect.left()+INSET+7, rect.center().y())
        if self.kind == "normal":
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(accent))
            star = QPainterPath()
            star.moveTo(0, -9)
            star.quadTo(1, -1, 8, 0)
            star.quadTo(1, 1, 0, 9)
            star.quadTo(-1, 1, -8, 0)
            star.quadTo(-1, -1, 0, -9)
            painter.drawPath(star)
            painter.drawEllipse(QPointF(6, -6), 1.5, 1.5)
        else:
            painter.setBrush(QColor(accent))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(), 8, 8)
            painter.setPen(QPen(Qt.white, 1.9, Qt.SolidLine, Qt.RoundCap))
            if self.kind == "success":
                painter.drawLine(-4, 0, -1, 3)
                painter.drawLine(-1, 3, 4, -3)
            else:
                painter.drawLine(0, -4, 0, 1)
                painter.drawPoint(0, 4)
        painter.restore()

        pos = QPointF(rect.left()+INSET+ICON, rect.top()+12)
        painter.setClipRect(QRectF(pos.x()-2, pos.y()-1, rect.width()-INSET-ICON, self.text_height+2))
        painter.setPen(QColor(ink))
        for layout in self.layouts:
            layout.draw(painter, pos)
        painter.restore()


class Bubble(QLabel):
    def __init__(self):
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setTextFormat(Qt.PlainText)
        self.balloon = None
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.tick)

    def notify(self, text, pet, passthrough=True, warning=False, success=False):
        self.setWindowFlag(Qt.WindowTransparentForInput, passthrough)
        self.setText(text)
        area = pet.screen().availableGeometry()
        prefs = pet.prefs
        font = bubble_font(prefs.bubble_font_family, prefs.bubble_font_size)
        kind = "warning" if warning else "success" if success else "normal"
        room_up = pet.y() - area.top()
        room_down = area.bottom()+1 - (pet.y()+pet.height())
        width = min(area.width(), 360)
        height = max(room_up, room_down)
        self.balloon = Balloon(text, font, width, kind, height)
        self.setFixedSize(self.balloon.width, self.balloon.height)
        center = pet.x() + pet.width()//2
        x = max(area.left(), min(center-self.width()//2, area.right()+1-self.width()))
        self.above = room_up >= self.height() or room_up >= room_down
        y = pet.y()-self.height() if self.above else pet.y()+pet.height()
        self.tip = center - x
        self.move(x, max(area.top(), min(y, area.bottom()+1-self.height())))
        self.remaining, self.last = 4.0, monotonic()
        self.show()
        self.update()
        self.timer.start()

    def paintEvent(self, event):
        if self.balloon:
            with QPainter(self) as painter:
                self.balloon.draw(painter, self.tip, self.above)

    def tick(self):
        now = monotonic()
        if not self.geometry().contains(QCursor.pos()):
            self.remaining -= now - self.last
        self.last = now
        if self.remaining <= 0:
            self.hide()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)


class BubbleSample(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(110)
        self.sample_font = bubble_font("", 13)

    def paintEvent(self, event):
        sample = Balloon("摸摸头，今天也辛苦啦！", self.sample_font, self.width())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#26233F"))
            painter.drawRoundedRect(self.rect(), 12, 12)
            painter.translate((self.width()-sample.width)/2, (self.height()-sample.height)/2)
            sample.draw(painter, sample.width/2)
