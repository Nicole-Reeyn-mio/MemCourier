"""Two-step enrollment with a separately retryable first snapshot."""

from functools import partial
from pathlib import Path

from PySide6.QtCore import QDir, QPropertyAnimation, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QFileDialog, QGraphicsOpacityEffect, QLineEdit,
                               QScrollArea, QVBoxLayout, QWidget)

from .. import projects as core
from ..config import ConfigError
from ..registry import default_export_dir, read_registry
from . import projects
from .project_ui import ProjectDialog, button, card, message, row
from .ui import error_text, label


def _path(field):
    raw = field.text().strip().strip('"')
    return Path.home() / raw[2:] if raw.startswith("~/") else Path(raw)


def _connect(candidate, name, enabled, folder, retry, raw):
    entry = core.enroll_project(candidate, name, enabled=enabled, folder=folder, retry=retry,
                                expected_raw=raw)
    try:
        return core.finish_enrollment(entry, folder), None, None
    except (ConfigError, OSError) as exc:
        return None, entry, error_text(exc)


class EnrollDialog(ProjectDialog):
    def __init__(self, pet, write_clipboard=None):
        super().__init__(pet, "接入新项目", "选择本地文件夹，连接 Gemini 项目记忆。", "1 / 2   项目设置")
        self.write_clipboard = write_clipboard or (lambda s: QGuiApplication.clipboard().setText(s))
        self.candidate = self.retry = self.receipt = None
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.outer.addWidget(self.scroll)
        self.form = QWidget()
        layout = QVBoxLayout(self.form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.scroll.setWidget(self.form)

        panel, fields = card()
        layout.addWidget(panel)
        fields.addWidget(label("项目文件夹", "field"))
        self.root = QLineEdit()
        self.root.setPlaceholderText("粘贴项目完整路径，或从电脑中选择")
        self.browse = button("浏览…", lambda: self.choose(self.root))
        fields.addLayout(row(self.root, self.browse))
        self.detected = label()
        self.detected.setWordWrap(True)
        self.detected.hide()
        fields.addWidget(self.detected)
        fields.addSpacing(4)
        fields.addWidget(label("项目代号", "field"))
        self.name = QLineEdit()
        self.name.setPlaceholderText("选择文件夹后自动建议，例如 notes-demo")
        fields.addWidget(self.name)
        self.validity = label()
        self.validity.setWordWrap(True)
        fields.addWidget(self.validity)

        panel, drive = card()
        layout.addWidget(panel)
        self.publish = QCheckBox("开启 Google Drive 发布并立即生成首个快照（.snapshot.txt）")
        self.publish.setChecked(True)
        drive.addWidget(self.publish)
        self.drive_hint = label("", "hint")
        self.drive_hint.setWordWrap(True)
        drive.addWidget(self.drive_hint)
        self.folder = QLineEdit()
        self.folder.setPlaceholderText("例如 ~/AI-Sync")
        self.change = button("浏览…", self.choose_drive)
        drive.addLayout(row(self.folder, self.change))
        self.alert = label("", "alert")
        self.alert.setWordWrap(True)
        self.alert.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.alert.hide()
        layout.addWidget(self.alert)
        self.privacy = label("导出前会检查敏感信息。此后的每次导出都由你手动触发。", "hint")
        self.privacy.setWordWrap(True)
        layout.addWidget(self.privacy)
        layout.addStretch()

        self.cancel = button("取消", self.reject)
        self.submit = button("", self.start, "main")
        self.outer.addLayout(row(None, self.cancel, self.submit))
        self.submit.setDefault(True)
        self.raw = b""
        self.config_error = ""
        try:
            self.raw = read_registry() or b""
            folder = default_export_dir(self.raw)
            if folder:
                self.folder.setText(str(folder))
                self.folder.setReadOnly(True)
                self.change.setText("修改")
        except (OSError, ConfigError) as exc:
            self.config_error = error_text(exc)
        self.root.textChanged.connect(self.detect)
        self.name.textChanged.connect(self.validate)
        self.folder.textChanged.connect(self.validate)
        self.publish.toggled.connect(self.validate)
        self.validate()
        self.resize(640, min(548, pet.screen().availableGeometry().height() - 46))

    def choose(self, field):
        path = QFileDialog.getExistingDirectory(self, "选择项目文件夹" if field is self.root
                                                else "选择 Google Drive 同步文件夹", field.text())
        if path:
            field.setText(QDir.toNativeSeparators(path))

    def choose_drive(self):
        if self.folder.isReadOnly():
            self.folder.setReadOnly(False)
            self.change.setText("浏览…")
            self.folder.setFocus()
            self.folder.selectAll()
        else:
            self.choose(self.folder)

    def detect(self):
        self.alert.hide()
        self.candidate = None
        self.detected.hide()
        self.name.setReadOnly(False)
        self.name.clear()
        if self.root.text().strip():
            try:
                item = self.candidate = core.inspect_project(_path(self.root))
                self.name.setReadOnly(item.project is not None)
                self.name.setText(item.project or core.suggest_project_id(item.root))
                if item.existing:
                    message(self.detected, "检测到已有 MemCourier 项目，将直接登记并保留现有记忆，不会覆盖 STATE.md。", "success")
            except (ConfigError, OSError, ValueError) as exc:
                message(self.detected, error_text(exc), "error")
        self.validate()

    def validate(self):
        valid = False
        if self.config_error:
            message(self.validity, self.config_error, "error")
        elif self.candidate:
            try:
                core.validate_enrollment(self.candidate, self.name.text(), self.raw, retry=self.retry)
                message(self.validity, "代号可用，快照文件名为 " + self.name.text() + ".snapshot.txt", "success")
                valid = True
            except ConfigError as exc:
                message(self.validity, str(exc).split("可用 --project")[0], "error")
        else:
            message(self.validity, "使用 1–64 位小写字母、数字、短横线或下划线，以字母或数字开头。")
        enabled = self.publish.isChecked()
        self.privacy.setVisible(enabled)
        self.folder.setVisible(enabled)
        self.change.setVisible(enabled)
        if not enabled:
            message(self.drive_hint, "仅登记到本机。以后可以在项目管理里开启发布。")
        elif not _path(self.folder).is_absolute():
            message(self.drive_hint, "请选择 Google Drive 同步文件夹，作为本机默认导出目录。", "error")
            valid = False
        elif self.folder.isReadOnly():
            message(self.drive_hint, "使用本机默认同步目录")
        else:
            message(self.drive_hint, "保存为本机默认同步目录，其他使用默认目录的项目也将随之切换。")
        existing = self.candidate and self.candidate.existing
        text = "登记项目并生成快照" if existing else "一键初始化并生成快照"
        if self.retry:
            text = "重试生成快照"
        self.submit.setText(text if enabled else "仅初始化本地项目")
        self.submit.setEnabled(valid and not self.pet.jobs.busy)

    def start(self):
        if not self.submit.isEnabled() or self.pet.jobs.busy:
            return
        if self.receipt:
            self.accept()
            return
        self.form.setEnabled(False)
        self.cancel.setEnabled(False)
        self.submit.setEnabled(False)
        self.alert.hide()
        self.pet.set_frame("eat")
        self.face("eat")
        task = partial(_connect, self.candidate, self.name.text(), self.publish.isChecked(),
                       _path(self.folder) if self.publish.isChecked() else None, self.retry, self.raw)
        self.pet.jobs.start(task, self.finished_job)

    def finished_job(self, result, error):
        self.form.setEnabled(True)
        self.cancel.setEnabled(True)
        if result:
            self.receipt, self.retry, error = result
        if error:
            if self.retry:
                self.root.setReadOnly(True)
                self.browse.setEnabled(False)
                self.name.setReadOnly(True)
                error = "本机登记已保存。请修正后重试。\n" + error
            try:
                updated = read_registry() or b""
                if default_export_dir(updated) != default_export_dir(self.raw) and not self.retry:
                    self.folder.setText(str(default_export_dir(updated) or ""))
                    self.folder.setReadOnly(False)
                    self.change.setText("浏览…")
                self.raw = updated
                if self.retry:
                    self.candidate = core.inspect_project(self.retry.root)
            except (ConfigError, OSError) as exc:
                self.config_error = error_text(exc)
            self.validate()
            self.pet.set_frame("wait")
            self.pet.play("alert")
            self.face("wait")
            message(self.alert, error, "alert")
            self.scroll.ensureWidgetVisible(self.alert)
            return
        self.pet.prefs.recent = self.receipt.entry.name
        self.pet.persist()
        self.pet.set_frame("grin")
        self.pet.play("success")
        self.show_result()

    def show_result(self):
        receipt = self.receipt
        self.face("grin")
        self.title.setText("MemCourier · 项目已接入")
        self.subtitle.setText("快照已写入同步目录，请等待 Drive 上传。" if receipt.target else "已登记到本机，未导出快照。")
        self.badge.setText("2 / 2   连接 Skill")
        self.cancel.hide()
        self.submit.setText("完成")
        self.submit.setEnabled(True)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        panel, details = card()
        layout.addWidget(panel)
        details.addLayout(row(label(receipt.entry.name, "heading"), None,
                              label("revision   " + (receipt.revision or "缺少 STATE.md"), "badge")))
        for title, path in [("项目目录", receipt.entry.root), ("快照文件", receipt.target)]:
            value = QLineEdit(str(path) if path else "尚未生成")
            value.setReadOnly(True)
            value.setStyleSheet("font-size:12px;")
            value.setCursorPosition(len(value.text()))
            value.setToolTip(value.text())
            details.addLayout(row(label(title, "hint"), value))
        self.open_project = button("打开项目目录", lambda: self.open(receipt.entry.root))
        self.open_drive = button("打开网盘快照目录", lambda: self.open(receipt.target.parent))
        self.open_drive.setEnabled(receipt.target is not None)
        details.addLayout(row(self.open_project, self.open_drive, None))
        panel, steps = card()
        layout.addWidget(panel)
        steps.addWidget(label("接下来，前往网页版 Gemini", "field"))
        last = (f"关联 Google 云端硬盘里的 {receipt.target.name}" if receipt.target else
                "在项目快捷操作中复制快照，粘贴到 Gemini 对话中。")
        for index, line in enumerate(("新建或打开 Skill", "复制下方的指令模板，按 Ctrl + V 粘贴到 Skill", last), 1):
            guide = label(f"{index}.  {line}")
            guide.setWordWrap(True)
            steps.addWidget(guide)
        self.copy = button("一键复制 Gemini Skill 指令模板", self.copy_template, "main")
        steps.addWidget(self.copy)
        self.notice = label()
        self.notice.setWordWrap(True)
        self.notice.hide()
        steps.addWidget(self.notice)
        layout.addStretch()
        self.scroll.setWidget(page)
        self.scroll.verticalScrollBar().setValue(0)
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        self.fade = QPropertyAnimation(effect, b"opacity", self)
        self.fade.setDuration(180)
        self.fade.setStartValue(0.)
        self.fade.setEndValue(1.)
        self.fade.finished.connect(lambda: page.setGraphicsEffect(None))
        self.fade.start()

    def copy_template(self):
        try:
            self.write_clipboard(core.load_gemini_skill_template())
            message(self.notice, "已复制模板，可直接去网页版 Gemini 粘贴。", "success")
        except (OSError, UnicodeError, RuntimeError, ConfigError):
            message(self.notice, "复制失败，请检查模板和剪贴板后重试。", "error")
        self.scroll.ensureWidgetVisible(self.notice)

    def open(self, folder):
        try:
            projects.open_path(folder)
        except (OSError, ConfigError) as exc:
            message(self.notice, error_text(exc), "error")

    def reject(self):
        if not self.pet.jobs.busy:
            super().reject()

    def done(self, result):
        self.pet.set_frame("idle")
        super().done(result)
