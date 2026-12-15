"""Guard project inputs and snapshot destinations."""

import stat
from pathlib import Path

from .config import ConfigError


def check_path(path: Path, *, directory: bool = False) -> bool:
    """Reject symlinks and Windows junctions even when their targets are missing."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    linked = (stat.S_ISLNK(info.st_mode) or
              getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    expected_type = stat.S_ISDIR if directory else stat.S_ISREG
    if linked or not expected_type(info.st_mode):
        raise ConfigError("目标为链接、目录联接或非预期文件类型，已停止。")
    return True


def read_optional(path: Path) -> bytes | None:
    check_path(path.parent, directory=True)
    return path.read_bytes() if check_path(path) else None


def project_settings(folder: Path) -> tuple[Path, bytes | None]:
    """Keep using the legacy lock file while older clients can write this project."""
    current = folder / "memcourier.toml"
    legacy = folder / "memsync.toml"
    data = read_optional(current)
    previous = read_optional(legacy)
    if previous is None:
        return current, data
    if data is not None and data != previous:
        raise ConfigError(".ai 下的新旧项目配置不同，请核对并移走旧版 memsync.toml 后重试。")
    return legacy, previous
