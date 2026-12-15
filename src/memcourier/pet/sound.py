"""Short, preloaded Qt effects. New gestures supersede earlier pending releases."""

from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QGuiApplication

from ..resources import resource_path
from .config import volume_level

SOUNDS = resource_path("pet", "assets", "sounds")
FILES = {"poke": "boing_press.wav", "release": "boing_release.wav",
         "success": "combo_chime.wav", "alert": "review_alert.wav"}


def _load_effects(parent):
    if QGuiApplication.platformName() in ("offscreen", "minimal", "vnc"):
        return {}
    try:
        from PySide6.QtMultimedia import QMediaDevices, QSoundEffect
        if QMediaDevices.defaultAudioOutput().isNull():
            return {}
        effects = {}
        for event, filename in FILES.items():
            path = SOUNDS / filename
            if path.is_file():
                effect = QSoundEffect(parent)
                effect.setSource(QUrl.fromLocalFile(str(path)))
                effects[event] = effect
        return effects
    except (ImportError, OSError, RuntimeError):
        return {}


class SoundPlayer(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.effects = _load_effects(self)
        self.release = QTimer(self, singleShot=True, interval=52)
        self.release.timeout.connect(self._bounce)
        self.current = None
        self.level = 0.

    def stop(self):
        self.release.stop()
        if self.current is not None:
            try:
                self.current.stop()
            except RuntimeError:
                pass
            self.current = None

    def _play(self, event):
        effect = self.effects.get(event)
        if effect is None:
            return False
        try:
            # Do not queue an effect if the backend is still initializing.
            if not effect.isLoaded():
                return False
            effect.setVolume(self.level)
            effect.play()
            self.current = effect
            return True
        except (OSError, RuntimeError):
            return False

    def _bounce(self):
        self.stop()
        self._play("release")

    def play(self, event, *, enabled=True, volume=0.7):
        self.stop()
        self.level = volume_level(volume)
        if not enabled or not self.level:
            return
        if self._play(event) and event == "poke":
            self.release.start()
