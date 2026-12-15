"""Process-local font registration; no system-wide installation."""

from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase

from .config import preferences_path

ROUND_FAMILIES = ("YouYuan", "幼圆", "Microsoft YaHei UI")


def register_fonts(folder: Path | None = None) -> list[str]:
    folder = folder or preferences_path().parent / "fonts"
    loaded = []
    try:
        files = sorted(folder.iterdir())
    except OSError:
        return loaded
    for path in files:
        if path.suffix.lower() not in (".ttf", ".otf"):
            continue
        try:
            if path.is_file():
                handle = QFontDatabase.addApplicationFont(str(path))
                if handle >= 0:
                    loaded.extend(QFontDatabase.applicationFontFamilies(handle))
        except (OSError, RuntimeError, ValueError):
            continue
    return loaded


def bubble_font(family: str, points: int) -> QFont:
    installed = set(QFontDatabase.families())
    choices = [name for name in dict.fromkeys((family, *ROUND_FAMILIES)) if name in installed]
    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    font.setFamilies(list(dict.fromkeys([*choices, *font.families()])))
    font.setPointSize(points)
    font.setWeight(QFont.Weight.Bold if choices and choices[0] in ("YouYuan", "幼圆")
                   else QFont.Weight.Medium)
    return font
