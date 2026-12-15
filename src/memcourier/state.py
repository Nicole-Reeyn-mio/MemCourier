"""Edit the eight Markdown sections without reformatting unrelated content."""

from dataclasses import dataclass
from difflib import unified_diff
import re

from .config import ConfigError
from .privacy import scan
from .protocol import Operation, SECTIONS

_HEADER = re.compile(r"(?m)^[ \t]*##[ \t]+([^\n]*)(?:\n|$)")


@dataclass(frozen=True)
class SectionChange:
    section: str
    actions: tuple[str, ...]
    diff: tuple[str, ...]


def _entry(line: str) -> str:
    return line.strip().removeprefix("- ").strip()


def _edit(body: str, op: Operation) -> str:
    lines = body.splitlines(keepends=True)
    if op.action == "remove":
        requested = set(op.items)
        if not requested.issubset({_entry(line) for line in lines}):
            raise ConfigError(f"「{op.section}」的 remove 条目未精确匹配，已取消整份补丁。")
        return "".join(line for line in lines if _entry(line) not in requested)

    if op.action == "replace":
        rows = list(op.items)
        if not rows:
            return "\n"
        prefix = ""
    else:
        seen = {_entry(line) for line in lines}
        rows = []
        for item in op.items:
            if item not in seen:
                seen.add(item)
                rows.append(item)
        if not rows:
            return body
        while lines and not lines[-1].strip():
            lines.pop()
        prefix = "".join(lines)
        if prefix and not prefix.endswith("\n"):
            prefix += "\n"
    return prefix + "".join(f"- {item}\n" for item in rows) + "\n"


def _masked_lines(body: str) -> list[str]:
    # A replace can legitimately remove an old secret. Never show it in a deletion.
    masked = {finding.line for finding in scan(body)}
    return ["[敏感行已隐藏]" if n in masked else line
            for n, line in enumerate(body.split("\n"), 1)]


def edit_sections(body: str, operations: tuple[Operation, ...]) -> tuple[str, tuple[SectionChange, ...]]:
    headers = list(_HEADER.finditer(body))
    names = [h[1].strip() for h in headers]
    if len(names) != len(SECTIONS) or set(names) != set(SECTIONS):
        raise ConfigError("STATE.md 必须完整包含 8 个固定二级标题，不能重复或混入未知章节，请人工核对。")

    original = {}
    for i, (name, header) in enumerate(zip(names, headers)):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(body)
        original[name] = body[header.end():end]
    updated = original.copy()
    actions: dict[str, list[str]] = {}
    for op in operations:
        updated[op.section] = _edit(updated[op.section], op)
        actions.setdefault(op.section, []).append(op.action)

    parts = [body[:headers[0].start()]]
    changes = []
    for name, header in zip(names, headers):
        title = header[0]
        if updated[name] != original[name]:
            if updated[name] and not title.endswith("\n"):
                title += "\n"
            diff = unified_diff(_masked_lines(original[name]), _masked_lines(updated[name]),
                                n=0, lineterm="")
            changes.append(SectionChange(name, tuple(actions[name]), tuple(diff)[2:]))
        parts.extend((title, updated[name]))
    return "".join(parts), tuple(changes)
