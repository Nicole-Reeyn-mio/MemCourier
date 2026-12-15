"""One canonical state representation for status, Drive and clipboard."""

from dataclasses import dataclass
from datetime import datetime
import hashlib
from pathlib import Path
import re

from .config import ConfigError, Project, decode
from .paths import project_settings, read_optional
from .privacy import check_privacy, scan


def normalize(raw: bytes) -> str:
    return decode(raw, "STATE.md").replace("\r\n", "\n").replace("\r", "\n")


def revision(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class Snapshot:
    project: Project
    body: str

    @classmethod
    def load(cls, root: Path) -> "Snapshot":
        folder = root / ".ai"
        _, settings = project_settings(folder)
        raw = read_optional(folder / "STATE.md")
        if settings is None or raw is None:
            raise ConfigError("缺少 .ai/memcourier.toml 或 .ai/STATE.md，请在项目根目录运行 memcourier init。")
        body = normalize(raw)
        if "\x00" in body:
            raise ConfigError("STATE.md 含空字符，无法安全生成文本快照。")
        return cls(Project.load(settings), body)

    @property
    def revision(self) -> str:
        return revision(self.body)

    @property
    def last_step(self) -> str:
        active = False
        step = ""
        for line in self.body.split("\n"):
            line = line.strip()
            if re.fullmatch(r"##\s+下一步\s*#*", line):
                active = True
                continue
            if not active:
                continue
            if re.match(r"#{1,2}(?:\s|$)", line):
                break
            item = re.sub(r"^(?:[-*+]|\d+[.)])(?:\s+|$)", "", line).strip()
            if item:
                step = item
        if scan(step):
            return "（疑似凭据，已隐藏）"
        return step or "空"

    def render(self) -> str:
        check_privacy(self.body)
        stamp = datetime.now().astimezone().isoformat(timespec="seconds")
        return (
            f"---\nproject: {self.project.name}\nrevision: {self.revision}\n"
            f"exported_at: {stamp}\nsource: .ai/STATE.md\n---\n\n{self.body}"
        )
