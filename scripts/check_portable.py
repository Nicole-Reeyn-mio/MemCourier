"""Run the exact released executable from fresh extraction paths."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

archive, = Path("dist").glob("MemCourier-v*-win64.zip")
with TemporaryDirectory(prefix="mc-") as temp, ZipFile(archive) as bundle:
    for name in ("English", "桌宠 验收"):
        folder = Path(temp) / name
        bundle.extractall(folder)
        env = {k: v for k, v in os.environ.items() if k.upper() not in
               ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV", "QT_PLUGIN_PATH")}
        env["PATH"] = os.environ["SystemRoot"] + r"\System32"
        result = subprocess.run([folder / "MemCourier.exe", "--self-test"], cwd=folder,
                                env=env, timeout=60)
        report = json.loads((folder / "memcourier-check.json").read_text(encoding="utf-8"))
        print(name, report)
        assert result.returncode == 0 and report["ok"]
        if env.get("QT_QPA_PLATFORM") != "offscreen":
            assert report["tray"] and len(report["audio"]) == 4
            assert all(isinstance(times, list) for times in report["audio"].values())
