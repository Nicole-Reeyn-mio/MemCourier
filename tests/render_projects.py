"""Regenerate the project dialogs with temporary sample data and no OS actions."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit

from memcourier.pet.apply_dialog import ApplyDialog
from memcourier.pet.settings_dialog import SettingsDialog
from memcourier.snapshot import Snapshot

from memcourier.pet.enroll_dialog import EnrollDialog
from memcourier.pet.manage_dialog import ManageDialog
from memcourier.pet.widget import Pet
from memcourier.projects import enroll_project, inspect_project
from memcourier.registry import set_default_export_dir

DOCS = Path(__file__).resolve().parents[1] / "docs"


def save(dialog, name):
    # Fail closed rather than capture an unexpected host path in published images.
    for widget in dialog.findChildren(QLabel) + dialog.findChildren(QLineEdit):
        assert str(Path.home()) not in widget.text()
    assert dialog.grab().save(str(DOCS / f"pet-{name}.png"))


def render(tmp):
    home = tmp / "home"
    home.mkdir()
    os.environ.update(HOME=str(home), USERPROFILE=str(home))
    assert Path.home() == home
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    if os.name == "nt":
        for name in ("msyh.ttc", "msyhbd.ttc", "msyhl.ttc"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["SystemRoot"]) / "Fonts" / name))
    drive = home / "AI-Sync"
    drive.mkdir()
    set_default_export_dir(drive)
    root = home / "Projects" / "demo-app"
    root.mkdir(parents=True)
    pet = Pet(read_clipboard=lambda: "", tray=False)
    wizard = EnrollDialog(pet, write_clipboard=lambda text: None)
    wizard.show()
    wizard.root.setText("~/Projects/demo-app")
    wizard.folder.setText("~/AI-Sync")
    wizard.root.setCursorPosition(0)
    wizard.submit.setFocus()
    QTest.qWait(70)
    assert wizard.submit.isEnabled()
    save(wizard, "enroll")
    wizard.submit.click()
    while pet.jobs.busy:
        QTest.qWait(20)
    assert wizard.receipt
    QTest.qWait(320)
    for field in wizard.findChildren(QLineEdit):
        if field.text().startswith(str(home)):
            field.setText("~/" + Path(field.text()).relative_to(home).as_posix())
    save(wizard, "connected")
    wizard.close()
    for name in ("archive", "paper", "research"):
        folder = root.parent / name
        folder.mkdir()
        enroll_project(inspect_project(folder), name, enabled=name == "research", folder=drive)
        if name == "archive":
            folder.rename(root.parent / "archived")
    manager = ManageDialog(pet)
    manager.show()
    QTest.qWait(70)
    for index, entry in enumerate(manager.entries):
        manager.table.item(index, 1).setText("~/" + entry.root.relative_to(home).as_posix())
    save(manager, "projects")
    manager.close()
    preview = ApplyDialog(lambda: "", pet.frames["wait"])
    preview.show()
    preview.load(json.dumps({
        "schema_version": 1, "project": "demo-app",
        "base_revision": Snapshot.load(root).revision,
        "summary": "确认导出格式，安排下一步验证。",
        "operations": [
            {"section": "已确认决策", "action": "append", "items": ["使用 Markdown 导出笔记"]},
            {"section": "下一步", "action": "append", "items": ["实现单篇导出，补充文件名冲突测试"]},
        ],
    }, ensure_ascii=False))
    assert preview.confirm.isEnabled()
    preview.detail.setText(preview.detail.text().replace(str(root), "~/Projects/demo-app"))
    QTest.qWait(70)
    save(preview, "preview")
    preview.close()
    settings = SettingsDialog(pet.prefs, pet.sound)
    settings.resize(540, 460)
    settings.show()
    QTest.qWait(70)
    save(settings, "settings")
    settings.close()
    pet.shutdown()
    pet.close()


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        render(Path(folder))
