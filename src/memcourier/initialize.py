"""Plan init before writing anything. Preserve existing files and project rules."""

import os
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .config import ConfigError, Project, decode, register, validate_id
from .paths import check_path as _check, project_settings, read_optional as _read
from .resources import resource_path

_BEGIN = "<!-- memcourier:begin -->"
_END = "<!-- memcourier:end -->"


def _template(name: str) -> bytes:
    data = resource_path("templates", name).read_bytes()
    return data.replace(b"\r\n", b"\n")


def _rules(original: bytes) -> bytes:
    text = decode(original, "AGENTS.md")
    old_begin, old_end = "<!-- memsync:begin -->", "<!-- memsync:end -->"
    if old_begin in text or old_end in text:
        if (text.count(old_begin) != 1 or text.count(old_end) != 1
                or text.index(old_begin) > text.index(old_end)
                or _BEGIN in text or _END in text):
            raise ConfigError("AGENTS.md 存在混用、重复或不完整的交接标记，请先核对。")
        # Preserve custom instructions, BOM, line endings and all surrounding bytes.
        before, _, rest = original.partition(old_begin.encode())
        body, _, after = rest.partition(old_end.encode())
        body = body.replace(b"## MemSync ", b"## MemCourier ", 1)
        return before + _BEGIN.encode() + body + _END.encode() + after
    if _BEGIN in text or _END in text:
        if (text.count(_BEGIN) != 1 or text.count(_END) != 1
                or text.index(_BEGIN) > text.index(_END)):
            raise ConfigError("AGENTS.md 的 MemCourier 标记不完整或重复，请先检查。")
        return original
    nl = b"\r\n" if "\r\n" in text else b"\n"
    gap = b"" if not text else (nl if text.endswith("\n") else nl * 2)
    return original + gap + _template("AGENTS.md").replace(b"\n", nl)


@dataclass(frozen=True)
class Change:
    path: Path
    before: bytes | None
    after: bytes
    label: str

    def write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        _check(self.path.parent, directory=True)
        handle = tempfile.NamedTemporaryFile(dir=self.path.parent, suffix=".tmp", delete=False)
        temp = Path(handle.name)
        try:
            with handle:
                handle.write(self.after)
                handle.flush()
                os.fsync(handle.fileno())
            if _read(self.path) != self.before:
                raise ConfigError("初始化期间文件已变化，请核对后重试。")
            if self.before is not None:
                temp.chmod(stat.S_IMODE(self.path.stat().st_mode))
            os.replace(temp, self.path)
        finally:
            temp.unlink(missing_ok=True)

    def undo(self) -> None:
        if _read(self.path) != self.after:
            raise ConfigError("初始化期间文件又有修改，已保留外部变更。")
        if self.before is None:
            self.path.unlink()
        else:
            Change(self.path, self.after, self.before, self.label).write()


def commit_changes(changes: list[Change]) -> None:
    done = []
    try:
        for change in changes:
            change.write()
            done.append(change)
    except (OSError, ConfigError, KeyboardInterrupt) as error:
        failed = []
        for change in reversed(done):
            try:
                change.undo()
            except (OSError, ConfigError):
                failed.append(change.label)
        if failed:
            raise ConfigError("以下文件无法自动恢复，请核对：" + "、".join(failed)) from error
        raise


@dataclass(frozen=True)
class InitResult:
    project: str
    actions: tuple[str, ...]
    chars: int
    warn_chars: int


def project_changes(root: Path, requested: str | None, *, enrolling: bool = False
                    ) -> tuple[Project, int, list[Change]]:
    """Plan local files. Enrollment leaves existing projects' rules untouched."""
    if requested is not None:
        validate_id(requested)
    settings = root / ".ai" / "memcourier.toml"
    state = root / ".ai" / "STATE.md"
    agents = root / "AGENTS.md"
    changes = []
    source, config = project_settings(settings.parent)
    if source != settings and _read(settings) is None:
        changes.append(Change(settings, None, config, ".ai/memcourier.toml"))
    if config is None:
        project = Project(validate_id(requested if requested is not None else root.name.lower()))
        changes.append(Change(settings, None, project.serialize(), ".ai/memcourier.toml"))
    else:
        project = Project.load(config)
        if requested is not None and requested != project.name:
            raise ConfigError("已有项目标识与 --project 不一致，未修改配置。")

    body = _read(state)
    if enrolling and config is not None and body is None:
        # Never publish an empty replacement for a missing project memory.
        return project, 0, changes
    existing = config is not None or body is not None
    if body is None:
        body = _template("STATE.md")
        changes.append(Change(state, None, body, ".ai/STATE.md"))
    chars = len(decode(body, "STATE.md").replace("\r\n", "\n").replace("\r", "\n"))

    if enrolling and existing:
        return project, chars, changes
    old_rules = _read(agents)
    rules = _rules(old_rules or b"")
    if rules != old_rules:
        changes.append(Change(agents, old_rules, rules, "AGENTS.md"))

    return project, chars, changes


def initialize(root: Path, machine: Path, requested: str | None = None,
               *, dry_run: bool = False) -> InitResult:
    root = root.resolve(strict=True)
    project, chars, changes = project_changes(root, requested)
    _check(machine.parent.parent, directory=True)
    local = _read(machine)
    updated = register(local or b"", project.name, root)
    if local != updated:
        changes.append(Change(machine, local, updated, "~/.config/memcourier/config.toml"))

    if not dry_run:
        commit_changes(changes)
    actions = tuple(("创建 " if c.before is None else "补充 ") + c.label for c in changes)
    return InitResult(project.name, actions, chars, project.warn_chars)
