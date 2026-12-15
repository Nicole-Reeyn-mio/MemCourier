"""Strict JSON input for MemCourier schema 1. No file I/O or command execution."""

from dataclasses import dataclass
import json
import re

from .config import ConfigError, decode, validate_id

SECTIONS = ("项目目标", "长期记忆", "已确认决策", "当前阶段", "最近完成", "当前阻塞", "下一步", "验证结果")
_ACTIONS = ("append", "replace", "remove")
_FENCE = re.compile(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n[ \t]*```", re.I | re.S)
_REQUIRED = {"schema_version", "project", "base_revision", "operations"}


@dataclass(frozen=True)
class Operation:
    section: str
    action: str
    items: tuple[str, ...]


@dataclass(frozen=True)
class Patch:
    project: str
    base_revision: str
    summary: str
    operations: tuple[Operation, ...]


def _object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for name, value in pairs:
        if name in result:
            raise ConfigError("补丁 JSON 含重复字段。")
        result[name] = value
    return result


def _invalid_number(_: str) -> None:
    raise ConfigError("JSON 不允许非有限数字。")


def _item(value: object) -> str:
    if not isinstance(value, str) or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", value):
        raise ConfigError("items 必须是非空单行字符串，不能包含换行或控制字符。")
    value = re.sub(r"^(?:-[ \t]+)+", "", value.lstrip()).strip()
    if not value or value.startswith("#"):
        raise ConfigError("条目不能为空或以 Markdown 标题开头。")
    return value


def _operation(data: object) -> Operation:
    if not isinstance(data, dict) or set(data) != {"section", "action", "items"}:
        raise ConfigError("每条操作只能包含 section、action 和 items，三者均必填。")
    section, action, items = data["section"], data["action"], data["items"]
    if section not in SECTIONS or action not in _ACTIONS:
        raise ConfigError("无效的 section 或 action，请使用固定章节和 append、replace、remove。")
    if not isinstance(items, list) or (not items and action != "replace"):
        raise ConfigError("items 必须为数组，仅 replace 可以使用空数组。")
    return Operation(section, action, tuple(_item(item) for item in items))


def parse_patch(text: str | bytes) -> Patch:
    if isinstance(text, bytes):
        text = decode(text, "补丁")
    text = text.strip().removeprefix("\ufeff").strip()
    fence = _FENCE.fullmatch(text)
    if fence:
        text = fence[1]
    try:
        data = json.loads(text, object_pairs_hook=_object, parse_constant=_invalid_number)
    except ConfigError:
        raise
    except (ValueError, RecursionError):
        raise ConfigError("请输入单个 JSON 对象，外围仅可使用一层 JSON 代码围栏。") from None
    if not isinstance(data, dict) or set(data) - {"summary"} != _REQUIRED:
        raise ConfigError("补丁顶层字段缺失或含未知字段。")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ConfigError("schema_version 必须为整数 1。")
    project = validate_id(data["project"])
    base = data["base_revision"]
    if not isinstance(base, str) or not re.fullmatch("[a-f0-9]{12}", base):
        raise ConfigError("base_revision 必须为 12 位小写十六进制字符串。")
    summary = data.get("summary", "")
    if not isinstance(summary, str):
        raise ConfigError("summary 必须是字符串。")
    operations = data["operations"]
    if not isinstance(operations, list) or not operations:
        raise ConfigError("operations 必须是非空列表。")
    ops = tuple(_operation(op) for op in operations)
    try:
        summary.encode()
        for op in ops:
            for item in op.items:
                item.encode()
    except UnicodeEncodeError:
        raise ConfigError("补丁包含无效 Unicode 字符。") from None
    return Patch(project, base, summary, ops)
