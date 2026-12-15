"""Independent floating desktop window in Qt logical coordinates."""

from functools import partial
from math import cos, pi, sin
from time import monotonic

from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QPoint, QRectF
from PySide6.QtGui import QGuiApplication, QIcon, QPainter
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QSystemTrayIcon, QWidget

from ..config import ConfigError
from . import projects
from .apply_dialog import ApplyDialog, looks_like_patch
from .bubble import Bubble
from .config import Preferences
from .enroll_dialog import EnrollDialog
from .manage_dialog import ManageDialog
from .settings_dialog import SettingsDialog
from .skins import SKINS, load_frames
from .sound import SoundPlayer
from .ui import Jobs, MENU, error_text


def placement(pos, area, size, snap=True, threshold=22, anchor=""):
    """Clamp a square to a work area. QRect.right/bottom are inclusive."""
    left, top = area.left(), area.top()
    right = max(left, area.right() + 1 - size)
    bottom = max(top, area.bottom() + 1 - size)
    x = max(left, min(pos.x(), right))
    y = max(top, min(pos.y(), bottom))
    edges = []
    if snap:
        if "left" in anchor or ("right" not in anchor and x-left <= threshold):
            x = left
            edges.append("left")
        elif "right" in anchor or right-x <= threshold:
            x = right
            edges.append("right")
        if "bottom" in anchor or bottom-y <= threshold:
            y = bottom
            edges.append("bottom")
    return QPoint(x, y), "-".join(edges)


class Pet(QWidget):
    def __init__(self, *, read_clipboard=None, tray=True):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle("MemCourier · 小 Gemini")
        self.prefs = Preferences.load()
        self.read_clipboard = read_clipboard or (lambda: QGuiApplication.clipboard().text())
        self.bubble = Bubble()
        self.sound = SoundPlayer(self)
        self.jobs = Jobs(self)
        self.dialog = None
        self.tray = None
        self.frame = "idle"
        self.press = None
        self.dragging = False
        self.pokes = []
        self.squash = 0.
        self.clock = QTimer(self, interval=40)
        self.clock.timeout.connect(self.animate)
        self.reset = QTimer(self, singleShot=True)
        self.reset.timeout.connect(self.rest)
        self.slide = QPropertyAnimation(self, b"pos", self)
        self.slide.setDuration(175)
        self.slide.setEasingCurve(QEasingCurve.OutCubic)
        self.slide.finished.connect(self.persist)
        self.refresh()
        if tray and QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(QIcon(self.frames["idle"]), self)
            self.tray.setToolTip("MemCourier · 小 Gemini")
            tray_menu = QMenu(self)
            tray_menu.setStyleSheet(MENU)
            tray_menu.addAction("显示 / 隐藏桌宠", self.toggle_pet)
            tray_menu.addAction("打开回写窗口…", self.open_dialog)
            tray_menu.addSeparator()
            tray_menu.addAction("退出", self.quit)
            self.tray.setContextMenu(tray_menu)
            self.tray.activated.connect(self.tray_activated)
            self.tray.show()
        app = QApplication.instance()
        app.aboutToQuit.connect(self.shutdown)
        app.screenRemoved.connect(self.reposition)
        app.screenAdded.connect(self.monitor)
        for screen in app.screens():
            self.monitor(screen)

    def monitor(self, screen):
        screen.availableGeometryChanged.connect(self.reposition)

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.toggle_pet()

    def toggle_pet(self):
        self.bubble.hide()
        self.setVisible(not self.isVisible())

    def play(self, event):
        self.sound.play(event, enabled=self.prefs.sound_enabled, volume=self.prefs.sound_volume)

    def mute(self, muted):
        self.prefs.sound_enabled = not muted
        if muted:
            self.sound.stop()
        self.persist()

    def notify(self, text, warning=False, *, success=False):
        if self.isVisible():
            self.bubble.notify(text, self, self.prefs.passthrough, warning, success)
        elif self.tray:
            self.tray.showMessage("MemCourier", text, QSystemTrayIcon.Information, 4000)

    def persist(self):
        self.prefs.x, self.prefs.y = self.x(), self.y()
        try:
            self.prefs.save()
        except OSError:
            self.notify("偏好未保存，请检查 pet.toml 的写入权限。", True)

    def refresh(self):
        p = self.prefs
        shown = self.isVisible()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, p.topmost)
        self.setWindowOpacity(p.opacity)
        self.setFixedSize(p.size_px, p.size_px)
        self.frames, self.missing = load_frames(p.skin, p.custom_path)
        self.setWindowIcon(QIcon(self.frames["idle"]))
        if self.tray:
            self.tray.setIcon(self.windowIcon())
        self.reposition()
        if shown:
            self.show()
            if self.missing:
                self.notify("缺少可用的 PNG，已用星星代替缺失表情。", True)
        self.update_timer()
        self.update()

    def reposition(self, *_):
        p = self.prefs
        pos = QPoint(p.x, p.y) if p.x is not None and p.y is not None else None
        screen = QGuiApplication.screenAt(pos + self.rect().center()) if pos is not None else None
        area = (screen or QGuiApplication.primaryScreen()).availableGeometry()
        if pos is None:
            pos = area.bottomRight() - self.rect().bottomRight()
        point, p.edge = placement(pos, area, self.width(), p.snap, 0, p.edge)
        self.move(point)

    def set_frame(self, frame, duration=0):
        self.reset.stop()
        self.frame = frame
        if duration:
            self.reset.start(duration)
        self.update_timer()
        self.update()

    def rest(self):
        waiting = self.dialog and self.dialog.isVisible() and self.dialog.confirm.isVisible()
        self.set_frame("wait" if waiting else "idle")

    def animate(self):
        if self.squash and monotonic() - self.squash > 0.36:
            self.squash = 0.
            self.update_timer()
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.update_timer()

    def hideEvent(self, event):
        self.clock.stop()
        self.bubble.hide()
        super().hideEvent(event)

    def update_timer(self):
        active = self.squash or (self.frame == "idle" and self.prefs.breathe)
        if active and self.isVisible():
            if not self.clock.isActive():
                self.clock.start()
        else:
            self.clock.stop()

    @property
    def mirrored(self):
        return self.prefs.edge.startswith("left")

    def paintEvent(self, event):
        now = monotonic()
        h = w = float(self.width())
        if self.squash:
            t = min(1., (now - self.squash)/0.36)
            pulse = sin(3*pi*t) * (1-t)**2
            h *= 1 - .17*pulse
            w *= 1 + .06*pulse
        elif self.frame == "idle" and self.prefs.breathe:
            h *= .989 + .011*cos(2*pi*now/4.0)
        x = self.width() - w if self.prefs.edge.startswith(("left", "right")) else (self.width()-w)/2
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            if self.mirrored:
                painter.translate(self.width(), 0)
                painter.scale(-1, 1)
            image = self.frames[self.frame]
            painter.drawPixmap(QRectF(x, self.height()-h, w, h), image, QRectF(image.rect()))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.slide.stop()
            self.press = event.globalPosition().toPoint()
            self.offset = self.press - self.pos()
            self.dragging = False
            self.bubble.hide()

    def mouseMoveEvent(self, event):
        if self.press is None:
            return
        now = event.globalPosition().toPoint()
        delta = now - self.press
        if delta.x() ** 2 + delta.y() ** 2 > 25:
            self.dragging = True
        if self.dragging:
            self.move(now - self.offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton:
            self.menu(event.globalPosition().toPoint())
            return
        if event.button() != Qt.LeftButton or self.press is None:
            return
        self.mouseMoveEvent(event)
        self.press = None
        if not self.dragging:
            self.clicked()
            return
        screen = QGuiApplication.screenAt(event.globalPosition().toPoint()) or self.screen()
        target, self.prefs.edge = placement(self.pos(), screen.availableGeometry(),
                                            self.width(), self.prefs.snap)
        self.dragging = False
        self.slide.setStartValue(self.pos())
        self.slide.setEndValue(target)
        self.slide.start()
        self.update()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.press = None
            self.open_dialog()

    def clicked(self):
        if self.jobs.busy or (self.dialog and self.dialog.jobs.busy):
            return
        text = self.read_clipboard()
        if looks_like_patch(text):
            self.open_dialog(text)
            return
        self.squash = now = monotonic()
        self.pokes = [t for t in self.pokes if now - t < 2.6] + [now]
        if len(self.pokes) >= 3:
            self.set_frame("grin", 1900)
            self.pokes.clear()
            self.play("success")
            self.notify("收到三次摸头！今天也要记得保存进度呀。")
        else:
            self.set_frame("xd", 950)
            self.play("poke")
            self.notify("复制 Gemini 的 JSON 补丁后，点我就能预览回写。")

    def open_dialog(self, text=None):
        if self.jobs.busy:
            return
        self.bubble.hide()
        if self.dialog is None:
            self.dialog = ApplyDialog(self.read_clipboard, self.frames["wait"])
            self.dialog.frame.connect(self.set_frame)
            self.dialog.completed.connect(self.success)
            self.dialog.alert.connect(partial(self.play, "alert"))
        dlg = self.dialog
        if dlg.isVisible():
            if isinstance(text, str):
                dlg.load(text)
        else:
            dlg.setWindowFlag(Qt.WindowStaysOnTopHint, self.prefs.topmost)
            if isinstance(text, str):
                dlg.load(text)
            else:
                dlg.read()
            area = self.screen().availableGeometry()
            dlg.resize(min(dlg.width(), area.width()), min(dlg.height(), area.height()-48))
            dlg.move(area.center() - dlg.rect().center())
            dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def success(self, project, text):
        self.prefs.recent = project
        self.persist()
        self.set_frame("grin", 2200)
        self.play("success")
        self.notify(text, success=True)

    def project_action(self, name, action):
        if self.jobs.busy or (self.dialog and self.dialog.jobs.busy):
            return
        self.set_frame("eat")
        def finished(text, error):
            if error:
                self.set_frame("wait", 4000)
                self.play("alert")
                self.notify(error, True)
            elif action == projects.status:
                self.rest()
                self.notify(text)
            else:
                self.success(name, text)
        self.jobs.start(partial(action, name), finished)

    def project_dialog(self, dialog_type):
        if self.jobs.busy or (self.dialog and self.dialog.jobs.busy):
            self.notify("正在处理项目，请稍后再试。")
            return
        self.bubble.hide()
        dialog = dialog_type(self)
        dialog.move(self.screen().availableGeometry().center() - dialog.rect().center())
        dialog.exec()
        dialog.deleteLater()

    def open_registered(self, name, state):
        try:
            projects.open_registered(name, state)
        except (ConfigError, OSError) as exc:
            self.set_frame("wait", 4000)
            self.play("alert")
            self.notify(error_text(exc), True)

    def choose_skin(self, key):
        if key == "custom" and not self.prefs.custom_path.is_dir():
            folder = QFileDialog.getExistingDirectory(self, "选择五帧 PNG 所在目录")
            if not folder:
                return
            self.prefs.custom_skin_dir = folder
        self.prefs.skin = key
        self.refresh()
        self.persist()

    def settings(self):
        dlg = SettingsDialog(self.prefs, self.sound)
        dlg.setWindowIcon(self.windowIcon())
        if dlg.exec():
            self.prefs = dlg.preferences()
            self.refresh()
            self.persist()

    def build_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(MENU)
        def paste():
            text = self.read_clipboard()
            self.open_dialog(text if looks_like_patch(text) else "")
        menu.addAction("接入新项目…", partial(self.project_dialog, EnrollDialog))
        registered = menu.addMenu("项目快捷操作")
        try:
            names = projects.names()
            if not names:
                registered.addAction("暂无项目，请先选择「接入新项目…」").setEnabled(False)
            for name in sorted(names, key=lambda n: n != self.prefs.recent):
                sub = registered.addMenu(name)
                for title, fn in [("查看项目状态", projects.status), ("导出快照到 Drive", projects.export),
                                  ("复制快照到剪贴板", projects.copy)]:
                    sub.addAction(title, partial(self.project_action, name, fn))
                sub.addSeparator()
                sub.addAction("打开项目目录", partial(self.open_registered, name, False))
                sub.addAction("打开 STATE.md", partial(self.open_registered, name, True))
        except (ConfigError, OSError) as exc:
            registered.addAction(error_text(exc)).setEnabled(False)
        skins = menu.addMenu("切换皮肤")
        for key, title in SKINS.items():
            action = skins.addAction(title, partial(self.choose_skin, key))
            action.setCheckable(True)
            action.setChecked(self.prefs.skin == key)
        menu.addAction("管理已登记项目…", partial(self.project_dialog, ManageDialog))
        menu.addAction("粘贴并预览 JSON 回写…", paste)
        menu.addSeparator()
        menu.addAction("外观与偏好设置…", self.settings)
        mute = menu.addAction("静音")
        mute.setCheckable(True)
        mute.setChecked(not self.prefs.sound_enabled)
        mute.toggled.connect(self.mute)
        menu.addSeparator()
        if self.tray:
            menu.addAction("隐藏到托盘", self.toggle_pet)
        menu.addAction("退出", self.quit)
        return menu

    def menu(self, pos):
        menu = self.build_menu()
        menu.exec(pos)
        menu.deleteLater()

    def shutdown(self):
        self.sound.stop()
        self.jobs.wait()
        if self.dialog:
            self.dialog.jobs.wait()
        self.persist()
        if self.tray:
            self.tray.hide()

    def quit(self):
        if self.jobs.busy or (self.dialog and self.dialog.jobs.busy):
            self.notify("正在处理项目，请稍后退出。")
            return
        QApplication.instance().quit()
