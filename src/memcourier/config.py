"""Project settings and lossless, local-only registration."""

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_WARN_CHARS = 1500
_PROJECT = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_RESERVED = re.compile(r"con|prn|aux|nul|(?:com|lpt)[1-9]")


class ConfigError(ValueError):
    """An actionable error that is safe to display without quoting file contents."""


def config_path() -> Path:
    return Path.home() / ".config" / "memcourier" / "config.toml"


def repo_path(raw: bytes, project: str) -> Path:
    """Resolve only a local registration. Never take a path from a patch."""
    data = _parse(raw, "本机 config.toml")
    projects = data.get("projects", {})
    entry = projects.get(validate_id(project)) if isinstance(projects, dict) else None
    path = entry.get("repo_path") if isinstance(entry, dict) else None
    if not isinstance(path, str) or "\x00" in path or not Path(path).is_absolute():
        raise ConfigError("未登记该项目或 repo_path 无效，请在目标项目中运行 memcourier init。")
    return Path(path)


def decode(raw: bytes, name: str) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ConfigError(f"{name} 需要使用 UTF-8 编码，未覆盖原文件。") from None


def _parse(raw: bytes, name: str) -> dict:
    try:
        return tomllib.loads(decode(raw, name))
    except tomllib.TOMLDecodeError:
        raise ConfigError(f"{name} 的 TOML 格式有误，请检查原文件。") from None


def validate_id(value: object) -> str:
    if not isinstance(value, str) or not _PROJECT.fullmatch(value) or _RESERVED.fullmatch(value):
        raise ConfigError(
            "项目标识必须以小写英文字母或数字开头，限 1–64 位小写字母、数字、-、_，"
            "不能使用 Windows 保留名。可用 --project notes-demo 指定。"
        )
    return value


@dataclass(frozen=True)
class Project:
    name: str
    warn_chars: int = DEFAULT_WARN_CHARS

    @classmethod
    def load(cls, raw: bytes) -> "Project":
        data = _parse(raw, ".ai/memcourier.toml")
        version = data.get("schema_version")
        if type(version) is not int or version != 1:
            raise ConfigError(".ai/memcourier.toml 只支持整数 schema_version = 1。")
        limit = data.get("warn_chars", DEFAULT_WARN_CHARS)
        if type(limit) is not int or limit < 1:
            raise ConfigError("warn_chars 必须为正整数。")
        return cls(validate_id(data.get("project")), limit)

    def serialize(self) -> bytes:
        return (f'schema_version = 1\nproject = "{self.name}"\n'
                f'warn_chars = {self.warn_chars}\n').encode()


def _entry(data: dict, project: str, root: Path) -> dict:
    projects = data.get("projects", {})
    if not isinstance(projects, dict):
        raise ConfigError("本机 projects 必须为 TOML 表。")
    entry = projects.get(project, {})
    if not isinstance(entry, dict) or type(entry.get("publish", False)) is not bool:
        raise ConfigError("请检查本机项目配置表及 publish 布尔值。")
    if "export_dir" in entry:
        folder = entry["export_dir"]
        if not isinstance(folder, str) or "\x00" in folder or not Path(folder).is_absolute():
            raise ConfigError("export_dir 必须为绝对路径。")
    if "repo_path" in entry:
        path = entry["repo_path"]
        if not isinstance(path, str) or "\x00" in path or not Path(path).is_absolute():
            raise ConfigError("repo_path 必须为绝对路径。")
        if Path(path).resolve() != root:
            raise ConfigError("该项目标识已登记到其他目录，请更换标识或核对本机 repo_path。")
    return entry


@dataclass(frozen=True)
class Publishing:
    publish: bool
    export_dir: Path | None

    @classmethod
    def load(cls, raw: bytes, project: str, root: Path) -> "Publishing":
        data = _parse(raw, "本机 config.toml")
        entry = _entry(data, project, root)
        defaults = data.get("defaults", {})
        if not isinstance(defaults, dict):
            raise ConfigError("本机 defaults 必须为 TOML 表。")
        folder = entry.get("export_dir", defaults.get("export_dir"))
        if folder is not None and (
            not isinstance(folder, str) or "\x00" in folder or not Path(folder).is_absolute()
        ):
            raise ConfigError("export_dir 必须为绝对路径。")
        return cls(entry.get("publish", False), Path(folder) if folder is not None else None)


def register(raw: bytes, project: str, root: Path) -> bytes:
    """Append a project table or fill its missing repo_path without reformatting TOML."""
    validate_id(project)
    name = "本机 config.toml"
    data = _parse(raw, name)
    entry = _entry(data, project, root)
    if "repo_path" in entry:
        return raw
    projects = data.get("projects", {})

    text = decode(raw, name)
    nl = "\r\n" if "\r\n" in text else "\n"
    line = "repo_path = " + json.dumps(str(root), ensure_ascii=False) + nl
    if project not in projects:
        sep = "" if not text else (nl if text.endswith("\n") else nl * 2)
        result = raw + f"{sep}[projects.{project}]{nl}{line}publish = false{nl}".encode()
    else:
        # Only edit explicit table headers. Never reserialize unrelated user settings.
        header = re.compile(
            rf"""(?m)^[ \t]*\[\s*projects\s*\.\s*(?:{project}|"{project}"|'{project}')"""
            r"[ \t]*\][ \t]*(?:#[^\r\n]*)?(?:\r?\n|\Z)"
        )
        matches = list(header.finditer(text))
        if len(matches) != 1:
            raise ConfigError("无法安全定位本机项目表，请手动添加 repo_path。")
        pos = matches[0].end()
        addition = ("" if text[:pos].endswith("\n") else nl) + line
        bom = raw[:3] if raw.startswith(b"\xef\xbb\xbf") else b""
        result = bom + (text[:pos] + addition + text[pos:]).encode()

    # Verify the edit did not change the meaning of any pre-existing setting.
    if project not in projects:
        entry["publish"] = False
    entry["repo_path"] = str(root)
    data.setdefault("projects", {})[project] = entry
    if _parse(result, name) != data:
        raise ConfigError("本机配置无法无损更新，请检查项目表。")
    return result
