"""One-time, non-destructive import of the pre-0.6 local profile."""

from pathlib import Path

from .config import ConfigError, config_path
from .initialize import Change, commit_changes
from .paths import check_path, read_optional


def _profile_files(old: Path):
    for name in ("config.toml", "pet.toml"):
        if check_path(old / name):
            yield Path(name)
    for subdir, suffixes in (("skin", {".png"}), ("fonts", {".ttf", ".otf"})):
        if check_path(old / subdir, directory=True):
            for path in (old / subdir).iterdir():
                if path.suffix.lower() in suffixes and check_path(path):
                    yield path.relative_to(old)


def prepare_machine(*, dry_run: bool = False) -> Path:
    """Preflight all files before importing. Previews can read the old registry in place."""
    machine = config_path()
    new = machine.parent
    old = new.with_name("memsync")
    marker = new / ".migrated-v0.6"
    if not check_path(new.parent, directory=True):
        return machine
    if read_optional(marker) is not None or not check_path(old, directory=True):
        return machine
    changes = []
    source = machine
    files = list(_profile_files(old))
    for relative in files:
        data = (old / relative).read_bytes()
        target = new / relative
        existing = read_optional(target)
        if existing is None:
            changes.append(Change(target, None, data, str(relative)))
            if target == machine:
                source = old / relative
        elif existing != data:
            raise ConfigError("本机新旧配置冲突，请核对 ~/.config/memsync 和 "
                              "~/.config/memcourier，备份并移走旧版目录后重试。")
    if dry_run:
        return source
    if files:
        changes.append(Change(marker, None, b"Imported v0.5 profile\n", marker.name))
        commit_changes(changes)
    return machine
