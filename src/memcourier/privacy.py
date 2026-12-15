"""Line-based checks. Diagnostics contain only trusted labels and masked examples."""

from dataclasses import dataclass
import re

from .config import ConfigError


@dataclass(frozen=True)
class Finding:
    line: int
    category: str
    masked: str


# No user-supplied context is echoed: even the text next to a match may be secret.
_RULES = (
    ("私钥", "-----BEGIN *** PRIVATE KEY-----",
     re.compile(r"-----BEGIN (?:[A-Z0-9-]+ )*PRIVATE KEY-----", re.I)),
    ("AI 密钥", "sk-***", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{8,}")),
    ("Google API 密钥", "AIza***", re.compile(r"(?<![A-Za-z0-9])AIza[\w-]{12,}", re.ASCII)),
    ("GitHub Token", "ghp_***", re.compile(r"(?<![A-Za-z0-9])ghp_[a-zA-Z0-9_]{8,}")),
    ("GitHub Token", "gho_***", re.compile(r"(?<![A-Za-z0-9])gho_[a-zA-Z0-9_]{8,}")),
    ("GitHub Token", "github_pat_***", re.compile(r"(?<![A-Za-z0-9])github_pat_[\w-]{8,}", re.ASCII)),
    ("AWS 访问密钥", "AKIA***", re.compile(r"(?<![A-Za-z0-9])AKIA[A-Z0-9]{16}")),
    ("Slack Token", "xoxb-***", re.compile(r"(?<![A-Za-z0-9])xoxb-[A-Za-z0-9-]{8,}")),
    ("Slack Token", "xoxp-***", re.compile(r"(?<![A-Za-z0-9])xoxp-[A-Za-z0-9-]{8,}")),
    ("Bearer Token", "Bearer ***", re.compile(r"(?<![a-z0-9])Bearer[ \t]+[a-z0-9._~+/-]{16,}", re.I)),
)
_ASSIGN = re.compile(
    r"""(?<![a-z0-9])(?P<key>api[_-]?key|password|passwd|secret|access_token|auth_token)"""
    r"""["']?\s*[:=]\s*(?:"([^"]*)"|'([^']*)'|(\$\{[^}]+\}|<[^>]+>|[^\s,;`}\]]+))""",
    re.I,
)
_PLACEHOLDER = re.compile(
    r"(?:[.·*…]+|x{3,}|<[^>]+>|\$\{[^}]+\}|\$[A-Za-z_]\w*|%[A-Za-z_]\w*%|"
    r"your[-_](?:api[-_]?key|password|secret|token|key)(?:[-_]here)?|"
    r"placeholder|example|redacted|changeme|replace[-_]me|none|null|示例|占位符|请替换)",
    re.I,
)


def scan(body: str) -> list[Finding]:
    findings = []
    for number, line in enumerate(body.split("\n"), 1):
        for category, masked, pattern in _RULES:
            if pattern.search(line):
                findings.append(Finding(number, category, masked))
        for match in _ASSIGN.finditer(line):
            value = next(v for v in match.groups()[1:] if v is not None).strip()
            if value and not _PLACEHOLDER.fullmatch(value):
                findings.append(Finding(number, "凭据赋值", match["key"] + "=***"))
    return findings


def check_privacy(body: str) -> None:
    findings = scan(body)
    if findings:
        details = "\n".join(
            f"STATE.md 第 {f.line} 行 · {f.category} · {f.masked}" for f in findings
        )
        raise ConfigError(f"隐私检查拦截，未发布。请移除敏感内容后重试。\n{details}")
