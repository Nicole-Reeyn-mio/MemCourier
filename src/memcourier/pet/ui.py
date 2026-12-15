"""Shared Qt styling and a serial worker for blocking file operations."""

from PySide6.QtCore import QElapsedTimer, QObject, QThread, Qt, QTimer, Slot
from PySide6.QtWidgets import QLabel

from ..config import ConfigError

STYLE = """
QDialog { background:#f8f8fd; }
QWidget { color:#25253c; font: 10pt "Microsoft YaHei UI"; }
QLabel { background:transparent; }
QLabel#heading { font-size:18px; font-weight:700; }
QLabel#muted { color:#63657a; font-size:12px; }
QLabel#badge { background:#eeeafe; color:#5543b6; padding:5px 10px; border-radius:9px; }
QLabel#alert { background:#fff1e7; color:#943e11; padding:10px; border-radius:8px; }
QLabel#ok { background:#e3f7f1; color:#11684b; padding:10px; border-radius:8px; }
QPushButton, QComboBox { background:white; border:1px solid #dcddea; padding:7px 13px; border-radius:7px; }
QPushButton:hover, QComboBox:hover { background:#f0edff; border-color:#aaa0ea; }
QPushButton:pressed {background:#e2dcff;}
QPushButton#main { background:#6850d9; color:white; border-color:#6850d9; font-weight:600; }
QPushButton#main:hover { background:#563ec6; }
QPushButton:disabled, QPushButton#main:disabled { background:#ececf4; color:#9393a6; border-color:#ececf4; }
QPlainTextEdit, QTextBrowser { border:1px solid #dedfec; background:white; border-radius:9px; padding:7px; }
QPlainTextEdit { font: 10pt "Consolas"; }
QSlider::groove:horizontal {height:5px; background:#ddddee; border-radius:2px;}
QSlider::handle:horizontal {background:#6952cf; width:16px; margin:-6px 0; border-radius:8px;}
QSlider::sub-page:horizontal {background:#9380ef; border-radius:2px;}
QCheckBox {spacing:8px;}
"""
MENU = """
QMenu {background:#fcfcff; color:#2d2947; border:1px solid #dddbea; padding:6px; font:10pt "Microsoft YaHei UI";}
QMenu::item { padding:7px 26px 7px 18px; border-radius:5px; }
QMenu::item:selected {background:#eae6fc; color:#513cbd;}
QMenu::separator {background:#e3e0ed; height:1px; margin:5px 7px;}
QMenu::item:disabled {color:#89879a;}
"""


def label(text="", name=""):
    item = QLabel()
    item.setTextFormat(Qt.PlainText)
    item.setText(text)
    item.setObjectName(name)
    return item


def error_text(error):
    if isinstance(error, ConfigError):
        return "\n".join([str(error), *getattr(error, "__notes__", [])])
    return "操作失败，请检查文件、权限和设备配置。"


class _Worker(QThread):
    def __init__(self, fn, parent):
        super().__init__(parent)
        self.fn = fn
        self.value = self.error = None

    def run(self):
        try:
            self.value = self.fn()
        except Exception as error:
            self.error = error_text(error)


class Jobs(QObject):
    """Complete on the GUI thread, even when the caller supplied a lambda."""

    worker = None

    @property
    def busy(self):
        return self.worker is not None

    def start(self, fn, done):
        if self.busy:
            return False
        self.callback = done
        self.elapsed = QElapsedTimer()
        self.elapsed.start()
        self.worker = _Worker(fn, self)
        self.worker.finished.connect(self._finish)
        self.worker.start()
        return True

    @Slot()
    def _finish(self):
        # Short filesystem operations would otherwise finish before the first repaint.
        remaining = 220 - self.elapsed.elapsed()
        if remaining > 0:
            QTimer.singleShot(remaining, self._finish)
            return
        task, callback = self.worker, self.callback
        self.worker = self.callback = None
        task.deleteLater()
        callback(task.value, task.error)

    def wait(self):
        if self.worker:
            self.worker.wait()
