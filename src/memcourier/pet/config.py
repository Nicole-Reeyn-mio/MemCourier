"""Preferences for the desktop companion. Never edit the CLI's registration file."""

from dataclasses import asdict, dataclass
import json
import math
import os
from pathlib import Path
import tempfile
import tomllib

from ..config import config_path


def preferences_path() -> Path:
    return config_path().with_name("pet.toml")


def volume_level(value) -> float:
    if type(value) not in (float, int) or (type(value) is float and not math.isfinite(value)):
        return 0.7
    return float(max(0, min(1, value)))


@dataclass
class Preferences:
    x: int | None = None
    y: int | None = None
    edge: str = "right-bottom"
    size_px: int = 120
    opacity: float = 1.0
    skin: str = "purple"
    custom_skin_dir: str = ""
    topmost: bool = True
    snap: bool = True
    breathe: bool = True
    passthrough: bool = True
    recent: str = ""
    bubble_font_family: str = ""
    bubble_font_size: int = 13
    sound_enabled: bool = True
    sound_volume: float = 0.7

    @property
    def custom_path(self) -> Path:
        if self.custom_skin_dir:
            return Path(self.custom_skin_dir)
        return preferences_path().parent / "skin"

    @classmethod
    def load(cls, path: Path | None = None) -> "Preferences":
        try:
            data = tomllib.loads((path or preferences_path()).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, RecursionError):
            return cls()
        prefs = cls()
        for key in ("topmost", "snap", "breathe", "passthrough", "sound_enabled"):
            if type(data.get(key)) is bool:
                setattr(prefs, key, data[key])
        x, y = data.get("x"), data.get("y")
        if all(type(v) is int and abs(v) < 1_000_000 for v in (x, y)):
            prefs.x, prefs.y = x, y
        size, opacity = data.get("size_px"), data.get("opacity")
        if type(size) is int and 64 <= size <= 180:
            prefs.size_px = size
        if type(opacity) in (int, float) and 0.25 <= opacity <= 1:
            prefs.opacity = float(opacity)
        if data.get("skin") in ("purple", "heterochromia", "custom"):
            prefs.skin = data["skin"]
        if data.get("edge") in ("", "left", "right", "bottom", "left-bottom", "right-bottom"):
            prefs.edge = data["edge"]
        prefs.sound_volume = volume_level(data.get("sound_volume"))
        font_size = data.get("bubble_font_size")
        if type(font_size) is int and 10 <= font_size <= 18:
            prefs.bubble_font_size = font_size
        for key in ("custom_skin_dir", "recent", "bubble_font_family"):
            val = data.get(key)
            if isinstance(val, str) and "\x00" not in val:
                setattr(prefs, key, val)
        return prefs

    def save(self, path: Path | None = None) -> None:
        path = path or preferences_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n"
                       for k, v in asdict(self).items() if v is not None)
        handle = tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False)
        try:
            with handle:
                handle.write(text.encode("utf-8"))
            os.replace(handle.name, path)
        finally:
            Path(handle.name).unlink(missing_ok=True)
