"""Resolve bundled files in source trees, pip installs and PyInstaller onedir builds."""

from importlib.resources import files
from pathlib import Path
import sys


def resource_path(*parts: str) -> Path:
    """Qt needs stable filesystem paths for the lifetime of its audio effects."""
    bundle = getattr(sys, "_MEIPASS", None)
    root = Path(bundle) / "memcourier" if bundle else files("memcourier")
    return Path(root.joinpath(*parts))
