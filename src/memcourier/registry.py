"""Conservative edits to the local project registry, with a TOML round-trip check."""

from dataclasses import dataclass
import json
from pathlib import Path
import re

from .config import ConfigError, _parse, config_path as machine_path, decode, validate_id
from .initialize import Change
from .paths import check_path, read_optional

_NAME = "本机 config.toml"
_HEADER = re.compile(r"(?m)^[ \t]*\[.+\][ \t]*(?:#[^\n]*)?$")


def read_registry(path: Path | None = None) -> bytes | None:
    path = path or machine_path()
    check_path(path.parent.parent, directory=True)
    return read_optional(path)


def _table(data: dict, name: str) -> dict:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ConfigError(f"本机 {name} 必须为 TOML 表。")
    return value


def default_export_dir(raw: bytes) -> Path | None:
    value = _table(_parse(raw, _NAME), "defaults").get("export_dir")
    if value is None:
        return None
    if not isinstance(value, str) or "\x00" in value or not Path(value).is_absolute():
        raise ConfigError("默认 export_dir 必须是绝对路径。")
    return Path(value)


@dataclass(frozen=True)
class Registration:
    name: str
    root: Path
    publish: bool


def registered_projects(raw: bytes) -> list[Registration]:
    projects = _table(_parse(raw, _NAME), "projects")
    result = []
    for name in sorted(projects):
        entry = _table(projects, validate_id(name))
        path = entry.get("repo_path")
        if path is None:
            continue
        if not isinstance(path, str) or "\x00" in path or not Path(path).is_absolute():
            raise ConfigError(f"{name} 的 repo_path 必须是绝对路径。")
        enabled = entry.get("publish", False)
        if type(enabled) is not bool:
            raise ConfigError(f"{name} 的 publish 必须是布尔值。")
        result.append(Registration(name, Path(path), enabled))
    return result


def _key(name: str) -> str:
    return rf"""(?:{name}|"{name}"|'{name}')"""


def _edit(raw: bytes, project: str | None, value: Path | bool | None) -> bytes:
    """None as value removes one explicit project table. Reject ambiguous syntax."""
    data = _parse(raw, _NAME)
    text = decode(raw, _NAME).replace("\r\n", "\n")
    if project is None:
        if not isinstance(value, Path) or not value.is_absolute() or "\0" in str(value):
            raise ConfigError("默认 export_dir 必须是绝对路径。")
        parts = ["defaults"]
        table = _table(data, "defaults")
        data["defaults"] = table
        key = "export_dir"
        value = str(value)
    else:
        parts = ["projects", validate_id(project)]
        projects = _table(data, "projects")
        if project not in projects:
            raise ConfigError(f"项目 {project} 未登记。")
        table = _table(projects, project)
        key = "publish"
        if value is not None and type(value) is not bool:
            raise ConfigError("publish 必须是布尔值。")

    pattern = r"\s*\.\s*".join(map(_key, parts))
    headers = list(_HEADER.finditer(text))
    matches = [(i, h) for i, h in enumerate(headers)
               if re.fullmatch(rf"\s*\[\s*{pattern}\s*\]\s*(?:#.*)?", h[0])]
    if not matches and project is None and not table:
        text = text.rstrip("\n") + ("\n\n" if text else "") + "[defaults]\n"
        start = end = len(text)
    elif len(matches) == 1:
        i, header = matches[0]
        start = header.end()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
    else:
        raise ConfigError("无法安全定位配置节，请检查 config.toml 中的独立表头。")

    section = text[start:end]
    if value is None:
        del projects[project]
        # Keep standalone comments, including comments for the following table.
        suffix = "".join(line for line in section.splitlines(keepends=True)
                         if line.lstrip().startswith("#"))
        text = text[:header.start()] + suffix + text[end:]
    else:
        literal = json.dumps(value, ensure_ascii=False)
        if key in table:
            expr = re.compile(
                rf"""(?m)^([ \t]*{_key(key)}[ \t]*=[ \t]*)"""
                r"""(?:true|false|'[^'\n]*'|"(?:\\.|[^"\\\n])*")(?=[ \t]*(?:#.*)?$)"""
            )
            section, count = expr.subn(lambda m: m[1] + literal, section)
            if count != 1:
                raise ConfigError(f"无法安全修改 {key}，请检查 config.toml。")
        else:
            section = f"\n{key} = {literal}" + (section or "\n")
        table[key] = value
        text = text[:start] + section + text[end:]

    result = text.encode("utf-8")
    parsed = _parse(result, _NAME)
    if value is None and not projects and "projects" not in parsed:
        del data["projects"]
    if parsed != data:
        raise ConfigError("无法保留其他配置，未写入 config.toml。")
    return result


def registry_change(path: Path, before: bytes | None, after: bytes) -> Change:
    return Change(path, before, after, "~/.config/memcourier/config.toml")


def _save(path: Path | None, project: str | None, value: Path | bool | None,
          expected: Registration | None = None) -> None:
    path = path or machine_path()
    before = read_registry(path)
    if expected and (expected.name != project or expected not in registered_projects(before or b"")):
        raise ConfigError("项目登记已变化，请刷新列表后重试。")
    after = _edit(before or b"", project, value)
    if before != after:
        registry_change(path, before, after).write()


def set_default_export_dir(folder: Path, config_path: Path | None = None) -> None:
    _save(config_path, None, folder)


def set_publish(project: str, enabled: bool, config_path: Path | None = None, *,
                expected: Registration | None = None) -> None:
    if type(enabled) is not bool:
        raise ConfigError("publish 必须是布尔值。")
    _save(config_path, validate_id(project), enabled, expected)


def unregister_project(project: str, config_path: Path | None = None, *,
                       expected: Registration | None = None) -> None:
    _save(config_path, validate_id(project), None, expected)


def enrollment_config(raw: bytes, project: str, enabled: bool, folder: Path | None) -> bytes:
    if type(enabled) is not bool:
        raise ConfigError("publish 必须是布尔值。")
    if folder is not None and default_export_dir(raw) != folder:
        raw = _edit(raw, None, folder)
    return _edit(raw, project, enabled)
