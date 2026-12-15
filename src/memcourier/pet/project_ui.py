"""Shared presentation for local project dialogs."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QPushButton,
                               QVBoxLayout)

from .ui import STYLE, label

PROJECT_STYLE = STYLE + """
QDialog {background:#f6f5fc;}
QFrame#card {background:white; border:1px solid #e5e3f1; border-radius:14px;}
QLabel#title {font-size:21px; font-weight:700; color:#2e2447;}
QLabel#field {font-weight:600; color:#393254;}
QLabel#hint {color:#716b87; font-size:13px;}
QLabel#success {color:#187157; font-size:13px;}
QLabel#error {color:#ac354e; font-size:13px;}
QLineEdit {padding:8px 10px; background:#fcfcff; border:1px solid #dddbea; border-radius:7px;
           selection-background-color:#6952cf; selection-color:white;}
QLineEdit:focus {border-color:#8366ef; background:white;}
QLineEdit:read-only {background:#f6f5fa; color:#69647d;}
QCheckBox {font-weight:600;}
QPushButton#danger:enabled {color:#aa344c; border-color:#efccd6;}
QPushButton#danger:hover:enabled {background:#fff0f4;}
QTableWidget {border:0; background:white; outline:0; selection-background-color:#eeeaff;
              selection-color:#403288;}
QTableWidget::item {border:0; padding:4px; border-bottom:1px solid #f2f1f8;}
QHeaderView::section {background:#f5f4fc; color:#655e80; border:0; padding:9px 8px; font-size:13px;}
QScrollArea, QScrollArea > QWidget > QWidget {border:none; background:transparent;}
"""


def button(title, action, name=""):
    item = QPushButton(title)
    item.setObjectName(name)
    item.setAutoDefault(False)
    item.clicked.connect(action)
    return item


def row(*widgets):
    layout = QHBoxLayout()
    layout.setSpacing(9)
    for widget in widgets:
        if widget is None:
            layout.addStretch()
        else:
            layout.addWidget(widget)
    return layout


def card():
    panel = QFrame()
    panel.setObjectName("card")
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(9)
    return panel, layout


def message(item, text="", kind="hint"):
    item.setText(text)
    item.setObjectName(kind)
    item.style().unpolish(item)
    item.style().polish(item)
    item.setVisible(bool(text))


class ProjectDialog(QDialog):
    def __init__(self, pet, title, subtitle, badge):
        super().__init__()
        self.pet = pet
        self.setWindowFlag(Qt.WindowStaysOnTopHint, pet.prefs.topmost)
        self.setWindowIcon(pet.windowIcon())
        self.setWindowTitle("MemCourier · " + title)
        self.setStyleSheet(PROJECT_STYLE)
        self.outer = QVBoxLayout(self)
        self.outer.setContentsMargins(22, 20, 22, 18)
        self.outer.setSpacing(15)
        self.avatar = label()
        self.face("idle")
        heading = QVBoxLayout()
        heading.setSpacing(3)
        self.title = label("MemCourier · " + title, "title")
        self.subtitle = label(subtitle, "hint")
        heading.addWidget(self.title)
        heading.addWidget(self.subtitle)
        self.badge = label(badge, "badge")
        header = row(self.avatar, None, self.badge)
        header.setAlignment(self.badge, Qt.AlignVCenter)
        header.insertLayout(1, heading)
        self.outer.addLayout(header)

    def face(self, frame):
        self.avatar.setPixmap(self.pet.frames[frame].scaled(
            52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation))
