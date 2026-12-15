"""Project discovery, enrollment and first export without a GUI dependency."""

from dataclasses import dataclass
from pathlib import Path
import re

from . import publish
from .config import ConfigError, Project, Publishing, config_path, register, validate_id
from .initialize import commit_changes, project_changes
from .paths import check_path, project_settings
from .registry import (Registration, enrollment_config, read_registry,
                       registered_projects, registry_change)
from .resources import resource_path
from .snapshot import Snapshot


def suggest_project_id(repo_path: Path) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", repo_path.name.lower()).strip("-")[:64].rstrip("-")
    try:
        return validate_id(slug)
    except ConfigError:
        return "project-1"


def load_gemini_skill_template() -> str:
    return resource_path("templates", "GEMINI_SKILL.md").read_text(encoding="utf-8-sig")


@dataclass(frozen=True)
class Candidate:
    root: Path
    project: str | None
    existing: bool


def inspect_project(root: Path) -> Candidate:
    if not root.is_absolute() or not check_path(root, directory=True):
        raise ConfigError("请选择已存在的项目文件夹，或粘贴完整路径。")
    root = root.resolve(strict=True)
    _, settings = project_settings(root / ".ai")
    has_state = check_path(root / ".ai/STATE.md")
    name = None if settings is None else Project.load(settings).name
    return Candidate(root, name, settings is not None or has_state)


def validate_enrollment(candidate: Candidate, name: str, raw: bytes, *,
                        retry: Registration | None = None) -> None:
    validate_id(name)
    if candidate.project and candidate.project != name:
        raise ConfigError("项目代号与 .ai/memcourier.toml 不一致。")
    entries = registered_projects(raw)
    if retry and (retry not in entries or retry.root != candidate.root or retry.name != name):
        raise ConfigError("项目登记已变化，请重新打开接入向导。")
    for entry in entries:
        if entry == retry:
            continue
        if entry.name == name:
            raise ConfigError(f"代号 {name} 已登记，请换一个代号或在项目管理中核对。")
        if entry.root == candidate.root:
            raise ConfigError(f"此文件夹已登记为 {entry.name}，请在项目管理中核对。")


def enroll_project(candidate: Candidate, name: str, *, enabled: bool, folder: Path | None,
                   retry: Registration | None = None, expected_raw: bytes | None = None) -> Registration:
    """Commit defaults, project files and registration together before any export."""
    current = inspect_project(candidate.root)
    if candidate != current:
        raise ConfigError("项目文件已变化，请重新选择文件夹。")
    machine = config_path()
    before = read_registry(machine)
    validate_enrollment(current, name, before or b"", retry=retry)
    if expected_raw is not None and (before or b"") != expected_raw:
        raise ConfigError("本机配置已变化，请重新核对代号和同步目录。")
    root = current.root
    if enabled and (folder is None or not folder.is_absolute() or not check_path(folder, directory=True)):
        raise ConfigError("请选择已存在的 Google Drive 同步文件夹。")
    _, _, changes = project_changes(root, name, enrolling=True)
    raw = register(before or b"", name, root)
    updated = enrollment_config(raw, name, enabled, folder if enabled else None)
    if enabled and Publishing.load(updated, name, root).export_dir != folder:
        raise ConfigError("此项目有单独的 export_dir，请核对项目的导出目录。")
    if updated != before:
        changes.append(registry_change(machine, before, updated))
    commit_changes(changes)
    return Registration(name, root, enabled)


@dataclass(frozen=True)
class Receipt:
    entry: Registration
    revision: str | None
    target: Path | None


def finish_enrollment(entry: Registration, folder: Path | None) -> Receipt:
    """Export failures leave a usable local registration for a safe retry."""
    if not check_path(entry.root, directory=True):
        raise ConfigError("项目文件夹已移动或删除。")
    if not check_path(entry.root / ".ai/STATE.md"):
        if entry.publish:
            raise ConfigError("未找到 .ai/STATE.md，请恢复原文件后重试。")
        return Receipt(entry, None, None)
    state = Snapshot.load(entry.root)
    if state.project.name != entry.name:
        raise ConfigError("项目代号已变化，请重新核对。")
    target = None
    if entry.publish:
        raw = read_registry() or b""
        config = Publishing.load(raw, entry.name, entry.root)
        if entry not in registered_projects(raw) or config.export_dir != folder:
            raise ConfigError("发布配置已变化，请重新核对。")
        target = publish.plan(config, state)
        publish.replace_snapshot(target, state.render().encode("utf-8"))
    return Receipt(entry, state.revision, target)
