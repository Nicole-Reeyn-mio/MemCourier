"""Publish one file. Never create a mount, export directory or separate sync record."""

import os
from pathlib import Path
import re
import tempfile
import time

from .config import ConfigError, Publishing
from .paths import check_path, read_optional
from .snapshot import Snapshot

_BACKOFF = (0.2, 0.5, 1.0)


def settings(machine: Path, root: Path, state: Snapshot) -> Publishing:
    check_path(machine.parent.parent, directory=True)
    raw = read_optional(machine) or b""
    return Publishing.load(raw, state.project.name, root.resolve())


def target_path(config: Publishing, state: Snapshot) -> Path | None:
    if config.export_dir is None:
        return None
    return config.export_dir / f"{state.project.name}.snapshot.txt"


def validate_target(target: Path) -> bool:
    if not check_path(target.parent, directory=True):
        raise ConfigError("export_dir 不存在或未挂载。请启动云端硬盘并检查目录。")
    return check_path(target)


def comparison(target: Path, state: Snapshot) -> str:
    try:
        if not validate_target(target):
            return "not exported（尚未导出）"
        # Look only inside the delimited header, never match a revision in the body.
        with target.open("rb") as f:
            head = f.read(4096).decode("utf-8-sig", errors="replace")
        lines = head.replace("\r\n", "\n").split("\n")
        end = lines.index("---", 1)
        header = lines[1:end]
        projects = [s for s in header if s.startswith("project:")]
        revisions = [s for s in header if s.startswith("revision:")]
        if (lines[0] != "---" or projects != [f"project: {state.project.name}"]
                or len(revisions) != 1 or not re.fullmatch(r"revision: [0-9a-f]{12}", revisions[0])):
            return "unknown（快照头无效或项目不匹配）"
        if revisions[0] == f"revision: {state.revision}":
            return "synced（本机快照版本一致，未验证云端）"
        return "outdated（本地已更新，待导出）"
    except ConfigError as exc:
        return f"unavailable（{exc}）"
    except ValueError:
        return "unknown（快照头无效）"
    except OSError:
        return "unavailable（无法访问导出目录或快照）"


def plan(config: Publishing, state: Snapshot) -> Path:
    target = target_path(config, state)
    if not config.publish or target is None:
        instructions = []
        if not config.publish:
            instructions.append(f"请在本机 [projects.{state.project.name}] 显式设置 publish = true")
        if target is None:
            instructions.append("请在本机 [defaults] 或项目表配置 export_dir 绝对路径")
        raise ConfigError("，".join(instructions) + "。")
    exists = validate_target(target)
    if not os.access(target.parent, os.W_OK) or (exists and not os.access(target, os.W_OK)):
        raise ConfigError("导出目录或目标文件不可写，请检查权限。")
    return target


def replace_snapshot(target: Path, payload: bytes) -> None:
    """Close the same-directory temporary file before replacing on Windows."""
    handle = tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False)
    temp = Path(handle.name)
    try:
        with handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        for attempt in range(len(_BACKOFF) + 1):
            try:
                os.replace(temp, target)
                return
            except PermissionError:
                if attempt == len(_BACKOFF):
                    raise ConfigError("目标被占用或权限不足，重试后仍无法替换。原快照未更新。") from None
                time.sleep(_BACKOFF[attempt])
    finally:
        temp.unlink(missing_ok=True)
