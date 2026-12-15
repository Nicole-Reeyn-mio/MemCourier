"""Exercise a clean install without writing the real user's config."""

import hashlib
import json
import os
from importlib.resources import files
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile
import tomllib


def smoke_test() -> None:
    exe = Path(sysconfig.get_path("scripts")) / ("memcourier.exe" if os.name == "nt" else "memcourier")
    for name in ("AGENTS.md", "STATE.md", "GEMINI_SKILL.md"):
        assert files("memcourier").joinpath("templates", name).read_bytes(), name
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "home"
        root = Path(tmp) / "示例 项目 📓"
        root.mkdir()
        home.mkdir()
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONIOENCODING", None)

        def run(*args, code=0):
            result = subprocess.run([str(exe), *args], cwd=root, env=env,
                                    capture_output=True, encoding="utf-8")
            assert result.returncode == code, result.stderr
            return result.stdout + result.stderr

        assert "init" in run("--help")
        assert "预览" in run("init", "--project", "smoke-test", "--dry-run")
        assert not list(root.iterdir()) and not list(home.iterdir())
        assert "创建" in run("init", "--project", "smoke-test")
        assert "无需修改" in run("init")
        assert (root / ".ai/STATE.md").read_text(encoding="utf-8").count("## ") == 8
        assert (root / "AGENTS.md").read_bytes().count(b"memcourier:begin") == 1
        config = home / ".config/memcourier/config.toml"
        entry = tomllib.loads(config.read_text(encoding="utf-8"))["projects"]["smoke-test"]
        assert entry == {"repo_path": str(root.resolve()), "publish": False}
        assert "publish: false" in run("status")
        assert "publish = true" in run("export", code=1)
        drive = Path(tmp) / "模拟 云盘 📚"
        drive.mkdir()
        config.write_bytes(
            (f"[defaults]\nexport_dir = '{drive}'\n[projects.smoke-test]\npublish = true\n").encode()
        )
        state = root / ".ai/STATE.md"
        initial = state.read_bytes().decode().replace("## 下一步\n", "## 下一步\n- 验证安装 📚\n")
        state.write_bytes(initial.replace("\n", "\r\n").encode("utf-8-sig"))
        target = drive / "smoke-test.snapshot.txt"
        assert "not exported" in run("status")
        assert "未写入" in run("export", "--dry-run") and not target.exists()
        assert "已写入" in run("export")
        assert "synced" in run("status")
        original = target.read_bytes()
        assert original.endswith(initial.encode())
        assert "copy" in run("copy", "--help")
        # Exercise the installed copy command with an in-memory sink, never the OS clipboard.
        script = """
from memcourier import cli, clipboard
values = []
clipboard.write_text = values.append
assert cli.main(["copy"]) == 0
assert len(values) == 1 and "验证安装 📚\\n" in values[0]
"""
        subprocess.run([sys.executable, "-c", script], cwd=root, env=env,
                       capture_output=True, check=True)
        assert "--route" in run("apply", "--help")
        old = state.read_bytes()
        # Restore the registration with publish enabled. Apply must leave the snapshot alone.
        with config.open("ab") as f:
            f.write(("repo_path = " + json.dumps(str(root), ensure_ascii=False) + "\n").encode())
        patch = json.dumps({
            "schema_version": 1, "project": "smoke-test",
            "base_revision": hashlib.sha256(initial.encode()).hexdigest()[:12],
            "operations": [{"section": "下一步", "action": "append", "items": ["校验回写 🎉"]}],
        }, ensure_ascii=False).encode("utf-8-sig")
        patch_path = root / "补丁 📚.json"
        patch_path.write_bytes(patch)
        assert "校验回写" in run("apply", "--file", str(patch_path), "--dry-run")
        assert state.read_bytes() == old and not (root / ".ai/backups").exists()
        result = subprocess.run([str(exe), "apply", "--stdin", "--route"], cwd=home,
                                env=env, input=patch, capture_output=True)
        assert result.returncode == 0, result.stderr.decode()
        assert "memcourier export" in result.stdout.decode()
        backup, = (root / ".ai/backups").iterdir()
        assert backup.read_bytes() == old
        updated = state.read_bytes()
        assert "校验回写 🎉" in updated.decode() and b"\r" not in updated
        assert not updated.startswith(b"\xef\xbb\xbf")
        assert "版本冲突" in run("apply", "--file", str(patch_path), code=1)
        assert state.read_bytes() == updated and target.read_bytes() == original
        state.write_bytes(b"password=fake-test-value")
        assert "隐私检查拦截" in run("export", code=1)
        assert target.read_bytes() == original
        for index in range(5):
            state.write_bytes(f"## 下一步\n- 第 {index} 次替换\n".encode())
            assert "outdated" in run("status")
            run("export")
            assert "synced" in run("status")
        assert list(drive.iterdir()) == [target]
    print("PASS: init, status, export, privacy, 5 replacements, mocked copy, apply, route, backup, conflict")


if __name__ == "__main__":
    smoke_test()
