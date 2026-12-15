"""Exercise the Windows UTF-8 pipe without opening or modifying the real clipboard."""

import os
import subprocess
from unittest.mock import Mock

import pytest

from memcourier import clipboard
from memcourier.config import ConfigError

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell transport")
TEXT = "---\nproject: demo\n---\n\n第二阶段 🎉\n中文 ' \" $(echo fake) \n"


def test_utf8_stdin_no_shell_arguments(monkeypatch):
    runner = Mock()
    monkeypatch.setattr(clipboard.subprocess, "run", runner)
    clipboard.write_text(TEXT)
    args, kwargs = runner.call_args
    assert "第二阶段" not in " ".join(args[0])
    assert kwargs["input"] == TEXT.encode("utf-8")
    assert kwargs["check"] and not kwargs.get("shell")
    assert "UnicodeText" in args[0][-1]


def test_clipboard_error_masks_subprocess_details(monkeypatch):
    error = subprocess.CalledProcessError(1, "powershell", stderr=TEXT)
    monkeypatch.setattr(clipboard.subprocess, "run", Mock(side_effect=error))
    with pytest.raises(ConfigError, match="剪贴板写入失败") as caught:
        clipboard.write_text(TEXT)
    assert TEXT not in str(caught.value)


def test_real_powershell_stream_round_trip_without_clipboard(tmp_path):
    # Use the production reader but send its value to stdout as raw UTF-8 bytes.
    script = """
[Console]::InputEncoding = [System.Text.Encoding]::GetEncoding(936)
""" + clipboard._READ_UTF8 + """
$bytes = [Text.Encoding]::UTF8.GetBytes($text)
[Console]::OpenStandardOutput().Write($bytes, 0, $bytes.Length)
"""
    assert "Clipboard" not in script
    result = subprocess.run(
        [*clipboard._powershell(), script], input=TEXT.encode(), capture_output=True,
        cwd=tmp_path, check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    assert result.stdout == TEXT.encode()
