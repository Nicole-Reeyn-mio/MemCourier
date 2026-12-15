"""Preview an immutable apply plan and commit only after an explicit click."""

from html import escape
from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QPlainTextEdit, QPushButton,
                               QTextBrowser, QVBoxLayout)

from .. import apply, publish
from ..config import ConfigError, config_path
from . import projects
from .ui import Jobs, STYLE, error_text, label


def looks_like_patch(text: str) -> bool:
    return text.lstrip().removeprefix("\ufeff").lstrip().startswith(("{", "```"))


def render_diff(plan):
    rows = []
    for change in plan.changes:
        verbs = {"append": "追加", "replace": "替换", "remove": "移除"}
        actions = " · ".join(verbs[a] for a in change.actions)
        rows.append(f'<tr><td style="background:#f1effc;color:#50429c">'
                    f'<b>{escape(change.section)}</b> &nbsp; · &nbsp; {actions}</td></tr>')
        for line in change.diff:
            if line.startswith("@@"):
                continue
            bg, fg = (("#e7f8f0", "#116542") if line.startswith("+") else
                      ("#ffedf1", "#a12445") if line.startswith("-") else
                      ("#f8f8fc", "#58556a"))
            if not line[1:]:
                content = "空行"
            else:
                content = escape(line[1:].removeprefix("- "))
            rows.append(f'<tr><td style="background:{bg};color:{fg};white-space:pre-wrap">'
                        f'{line[0]}　{content}</td></tr>')
    return '<table width="100%" cellspacing="2" cellpadding="7">' + "".join(rows) + "</table>"


class ApplyDialog(QDialog):
    frame = Signal(str)
    completed = Signal(str, str)
    alert = Signal()

    def __init__(self, read_clipboard, icon=None):
        super().__init__()
        self.read_clipboard = read_clipboard
        self.jobs = Jobs(self)
        self.plan = None
        self.setWindowTitle("MemCourier · 补丁预览")
        self.setStyleSheet(STYLE)
        self.resize(610, 570)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 20, 22, 18)
        outer.setSpacing(12)
        head = QHBoxLayout()
        if icon:
            self.setWindowIcon(QIcon(icon))
            avatar = label()
            avatar.setPixmap(icon.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            head.addWidget(avatar)
        head.addWidget(label("MemCourier · 预览本地回写", "heading"))
        head.addStretch()
        self.reload = QPushButton("从剪贴板重新读取")
        self.reload.clicked.connect(self.read)
        head.addWidget(self.reload)
        outer.addLayout(head)

        controls = QHBoxLayout()
        self.toggle = QPushButton("展开 JSON")
        self.toggle.setCheckable(True)
        self.toggle.toggled.connect(self._expand)
        self.retry = QPushButton("重新预览")
        self.retry.clicked.connect(self.preview)
        controls.addWidget(self.toggle)
        controls.addWidget(self.retry)
        controls.addStretch()
        self.badge = label("仅更新本地", "badge")
        controls.addWidget(self.badge)
        outer.addLayout(controls)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("在这里粘贴 Gemini 生成的 JSON 或代码块，然后点击「重新预览」。")
        self.editor.setFixedHeight(132)
        self.editor.textChanged.connect(self.invalidate)
        self.editor.hide()
        outer.addWidget(self.editor)
        self.detail = label()
        self.detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.detail.setWordWrap(True)
        self.detail.setStyleSheet("color:#55546e;")
        outer.addWidget(self.detail)
        self.summary = label()
        self.summary.setStyleSheet("font-weight:600;")
        self.summary.setWordWrap(True)
        outer.addWidget(self.summary)
        self.warning = label("", "alert")
        self.warning.setWordWrap(True)
        self.warning.hide()
        outer.addWidget(self.warning)
        self.diff = QTextBrowser()
        self.diff.setOpenLinks(False)
        self.diff.setPlaceholderText("通过校验后，这里会显示各章节的增删内容。")
        outer.addWidget(self.diff, 1)
        self.note = label("确认后先备份旧文件，再更新 STATE.md。不会自动导出。", "muted")
        self.note.setWordWrap(True)
        outer.addWidget(self.note)
        footer = QHBoxLayout()
        self.cancel = QPushButton("取消")
        self.cancel.clicked.connect(self.reject)
        footer.addWidget(self.cancel)
        footer.addStretch()
        self.export_button = QPushButton("导出最新快照到 Drive")
        self.export_button.clicked.connect(self.export)
        self.export_button.hide()
        footer.addWidget(self.export_button)
        self.confirm = QPushButton("确认回写")
        self.confirm.setObjectName("main")
        self.confirm.clicked.connect(self.commit)
        self.confirm.setEnabled(False)
        footer.addWidget(self.confirm)
        outer.addLayout(footer)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)

    def _expand(self, opened):
        self.toggle.setText("收起 JSON" if opened else "展开 JSON")
        self.editor.setVisible(opened)

    def invalidate(self):
        self.plan = None
        self.confirm.show()
        self.confirm.setEnabled(False)
        self.export_button.hide()
        self.cancel.setText("取消")
        self.badge.setText("仅更新本地")
        self.detail.clear()
        self.summary.clear()
        self.summary.hide()
        self.warning.hide()
        self.diff.clear()
        self.note.setText("确认后先备份旧文件，再更新 STATE.md。不会自动导出。")
        self.frame.emit("wait")

    def read(self):
        try:
            text = self.read_clipboard()
        except (ConfigError, OSError) as exc:
            self.load("")
            self._error(error_text(exc))
            return
        self.load(text if looks_like_patch(text) else "")

    def load(self, text):
        if self.jobs.busy:
            return
        self.invalidate()
        self.editor.setPlainText(text)
        self.toggle.setChecked(not bool(text.strip()))
        if text.strip():
            self.preview()
        else:
            self.detail.setText("等待粘贴补丁")
            self.editor.setFocus()

    def _message(self, text, *, ok=False):
        self.warning.setObjectName("ok" if ok else "alert")
        self.warning.style().unpolish(self.warning)
        self.warning.style().polish(self.warning)
        self.warning.setText(text)
        self.warning.show()

    def _error(self, text):
        self._message(text)
        self.frame.emit("wait")
        self.confirm.setEnabled(False)
        self.alert.emit()

    def preview(self):
        self.invalidate()
        try:
            plan = apply.preview_apply(self.editor.toPlainText(), route=True)
        except (ConfigError, OSError) as exc:
            if isinstance(exc, apply.PrivacyBlocked):
                self.editor.setPlainText("")
                self.toggle.setChecked(False)
            self._error(error_text(exc))
            return
        self.plan = plan
        self.badge.setText(plan.project)
        lines = [f"项目目录    {plan.root}", f"版本变化    {plan.old_revision}   →   {plan.new_revision}"]
        if plan.summary:
            self.summary.setText(plan.summary)
            self.summary.show()
        self.detail.setText("\n".join(lines))
        self.diff.setHtml(render_diff(plan))
        if not plan.changes:
            self._message("没有实际变更，无需回写。", ok=True)
        elif plan.chars > plan.warn_chars:
            self._message(f"共 {plan.chars} 字，超过建议的 {plan.warn_chars} 字。将保留全文。")
        self.confirm.setEnabled(bool(plan.changes))

    def _busy(self, busy):
        for control in (self.editor, self.toggle, self.cancel, self.retry,
                        self.reload, self.export_button):
            control.setEnabled(not busy)
        self.confirm.setEnabled(False)
        if busy:
            self.frame.emit("eat")

    def commit(self):
        if not self.plan or not self.confirm.isEnabled() or self.jobs.busy:
            return
        self._busy(True)
        self.jobs.start(partial(apply.execute_apply, self.plan), self._committed)

    def _committed(self, result, error):
        self._busy(False)
        if error:
            self.plan = None
            self._error(error)
            return
        plan = result.preview
        self.frame.emit("grin")
        self.confirm.hide()
        self.cancel.setText("关闭")
        self._message(f"已写入本地 · {plan.new_revision}\n备份  {result.backup}", ok=True)
        self.note.setText("本地已更新。尚未导出到 Drive。")
        self.completed.emit(plan.project, "本地回写成功")
        try:
            root, state = projects.load(plan.project, plan.root)
            enabled = publish.settings(config_path(), root, state).publish
        except (ConfigError, OSError):
            enabled = False
        self.export_button.setVisible(enabled)

    def export(self):
        if self.jobs.busy or not self.plan or not self.export_button.isVisible():
            return
        plan = self.plan
        self._busy(True)
        self.jobs.start(partial(projects.export, plan.project, plan.root, plan.new_revision),
                        self._exported)

    def _exported(self, text, error):
        self._busy(False)
        if error:
            self._error(error)
            return
        self.frame.emit("grin")
        self.note.setText(text)
        self.export_button.hide()
        self.completed.emit(self.plan.project, "快照已写入同步目录")

    def done(self, result):
        if not self.jobs.busy:
            self.editor.setPlainText("")
            self.invalidate()
            super().done(result)
            self.frame.emit("idle")

    def closeEvent(self, event):
        if self.jobs.busy:
            event.ignore()
        else:
            super().closeEvent(event)
