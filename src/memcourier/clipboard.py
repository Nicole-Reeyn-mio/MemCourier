"""Pass UTF-8 on stdin. Neither command arguments nor errors contain the snapshot."""

import os
from pathlib import Path
import subprocess

from .config import ConfigError

# Read the underlying byte stream rather than PowerShell's line-oriented pipeline.
_READ_UTF8 = """
$ErrorActionPreference = 'Stop'
$reader = [System.IO.StreamReader]::new([Console]::OpenStandardInput(),
    [System.Text.UTF8Encoding]::new($false, $true))
$text = $reader.ReadToEnd()
"""
_WRITE_UNICODE = """
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.Clipboard]::SetText($text, [System.Windows.Forms.TextDataFormat]::UnicodeText)
"""


def _powershell() -> list[str]:
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    return [str(exe), "-NoLogo", "-NoProfile", "-NonInteractive", "-STA", "-Command"]


def read_text() -> str:
    """Read CF_UNICODETEXT and return UTF-8 through the raw output stream."""
    if os.name != "nt":
        raise ConfigError("当前仅支持 Windows 系统剪贴板。")
    script = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$text = [System.Windows.Forms.Clipboard]::GetText([System.Windows.Forms.TextDataFormat]::UnicodeText)
$bytes = [System.Text.Encoding]::UTF8.GetBytes($text)
[Console]::OpenStandardOutput().Write($bytes, 0, $bytes.Length)
"""
    try:
        result = subprocess.run(
            [*_powershell(), script], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return result.stdout.decode("utf-8-sig")
    except (KeyError, OSError, UnicodeError, subprocess.SubprocessError):
        raise ConfigError("剪贴板读取失败，请检查 Windows PowerShell 或使用 --file。") from None


def write_text(text: str) -> None:
    if os.name != "nt":
        raise ConfigError("当前仅支持 Windows 系统剪贴板。")
    try:
        subprocess.run(
            [*_powershell(), _READ_UTF8 + _WRITE_UNICODE],
            input=text.encode("utf-8"), check=True, timeout=10,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (KeyError, OSError, subprocess.SubprocessError):
        raise ConfigError("剪贴板写入失败，请检查 Windows PowerShell 和剪贴板占用后重试。") from None
