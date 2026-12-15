"""Local-only two-step apply API. No terminal, clipboard or publishing dependencies."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
from itertools import count
import os
from pathlib import Path
import tempfile

from .config import ConfigError, Project, config_path, repo_path
from .paths import check_path, project_settings, read_optional
from .privacy import Finding, scan
from .protocol import parse_patch
from .snapshot import normalize, revision
from .state import SectionChange, edit_sections


class RevisionConflict(ConfigError):
    def __init__(self, expected: str, current: str):
        self.expected = expected
        self.current = current
        super().__init__(f"版本冲突：补丁期望 {expected}，本地当前 {current}。请基于最新快照重新生成补丁。")


class PrivacyBlocked(ConfigError):
    def __init__(self, findings: tuple[tuple[str, Finding], ...]):
        self.findings = findings
        super().__init__("\n".join(
            f"{source} 第 {f.line} 行 · {f.category} · {f.masked}" for source, f in findings
        ))


class WriteFailed(ConfigError):
    def __init__(self, backup: Path):
        self.backup = backup
        super().__init__(f"状态写入失败，请核对原文件。备份位置：{backup}")


@dataclass(frozen=True)
class ApplyPreview:
    project: str
    root: Path
    old_revision: str
    new_revision: str
    summary: str
    changes: tuple[SectionChange, ...]
    chars: int
    warn_chars: int
    _source: str | bytes = field(repr=False)
    _machine: Path | None = field(repr=False)
    _original_digest: bytes = field(repr=False)


@dataclass(frozen=True)
class ApplyResult:
    preview: ApplyPreview
    backup: Path | None


def _route(machine: Path, project: str) -> Path:
    check_path(machine.parent.parent, directory=True)
    path = repo_path(read_optional(machine) or b"", project)
    if not check_path(path, directory=True):
        raise ConfigError("登记的 repo_path 不存在，请检查本机项目配置。")
    return path.resolve(strict=True)


def _read(root: Path, project: str, expected: str) -> tuple[Project, bytes, str]:
    folder = root / ".ai"
    _, settings = project_settings(folder)
    raw = read_optional(folder / "STATE.md")
    if settings is None or raw is None:
        raise ConfigError("目标未初始化，缺少 .ai/memcourier.toml 或 .ai/STATE.md。")
    config = Project.load(settings)
    if config.name != project:
        raise ConfigError("补丁 project 与本地项目标识不一致，已停止。")
    body = normalize(raw)
    current = revision(body)
    if current != expected:
        raise RevisionConflict(expected, current)
    if "\x00" in body:
        raise ConfigError("STATE.md 含非法空字符，请人工核对。")
    return config, raw, body


def _prepare(text: str | bytes, root: Path | None,
             machine: Path | None) -> tuple[ApplyPreview, bytes, str]:
    patch = parse_patch(text)
    if machine is not None:
        target = _route(machine, patch.project)
        if root is not None and target != root:
            raise ConfigError("预览后 repo_path 已改变，请重新预览。")
    else:
        target = (root or Path.cwd()).resolve(strict=True)
    config, raw, body = _read(target, patch.project, patch.base_revision)
    candidate, changes = edit_sections(body, patch.operations)
    findings = tuple((source, finding)
                     for source, content in (("STATE.md", candidate), ("summary", patch.summary))
                     for finding in scan(content))
    if findings:
        raise PrivacyBlocked(findings)
    preview = ApplyPreview(
        project=patch.project, root=target, old_revision=patch.base_revision,
        new_revision=revision(candidate), summary=patch.summary, changes=changes,
        chars=len(candidate), warn_chars=config.warn_chars, _source=text, _machine=machine,
        _original_digest=sha256(raw).digest(),
    )
    return preview, raw, candidate


def preview_apply(text: str | bytes, *, root: Path | None = None,
                  route: bool = False, machine: Path | None = None) -> ApplyPreview:
    """Validate and plan without writing. Pass the returned object to execute_apply."""
    local = (machine or config_path()).absolute() if route else None
    return _prepare(text, None if route else root, local)[0]


@contextmanager
def _exclusive(folder: Path):
    """Serialize MemCourier writers without a persistent lock file or stale PID."""
    config, _ = project_settings(folder)
    check_path(folder, directory=True)
    check_path(config)
    with config.open("rb") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                # A byte beyond EOF: normal configuration reads remain possible.
                handle.seek(1 << 30)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ConfigError("项目正在写入或无法加锁，请稍后重试。") from None
        yield  # Closing the handle releases the lock, including on exception.


def _backup(folder: Path, old: str, raw: bytes) -> Path:
    backups = folder / "backups"
    if not check_path(backups, directory=True):
        backups.mkdir(exist_ok=True)
        check_path(backups, directory=True)
    stem = f"STATE.{datetime.now():%Y%m%d-%H%M%S}.{old}"
    for number in count():
        suffix = f".{number:02d}" if number else ""
        path = backups / f"{stem}{suffix}.md"
        try:
            handle = path.open("xb")
        except FileExistsError:
            continue
        try:
            with handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return path


def execute_apply(preview: ApplyPreview) -> ApplyResult:
    """Revalidate the exact plan and commit locally. Never auto-export."""
    folder = preview.root / ".ai"
    with _exclusive(folder):
        fresh, raw, candidate = _prepare(preview._source, preview.root, preview._machine)
        if fresh != preview:
            raise ConfigError("预览后项目配置或状态原始字节已变化，请重新预览。")
        if not fresh.changes:
            return ApplyResult(fresh, None)
        try:
            backup = _backup(folder, fresh.old_revision, raw)
        except OSError:
            raise ConfigError("创建 .ai/backups/ 备份失败，未修改 STATE.md。") from None

        target = folder / "STATE.md"
        try:
            handle = tempfile.NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False)
            temp = Path(handle.name)
            try:
                with handle:
                    handle.write(candidate.encode("utf-8"))
                    handle.flush()
                    os.fsync(handle.fileno())
                if fresh._machine and _route(fresh._machine, fresh.project) != fresh.root:
                    raise ConfigError("写入期间路由改变，已停止。")
                _, latest, _ = _read(fresh.root, fresh.project, fresh.old_revision)
                if latest != raw:
                    raise ConfigError("写入期间原文件发生变化，已停止。")
                os.replace(temp, target)
            finally:
                temp.unlink(missing_ok=True)
        except OSError:
            raise WriteFailed(backup) from None
        except ConfigError as exc:
            exc.add_note(f"备份位置：{backup}")
            raise
        return ApplyResult(fresh, backup)
