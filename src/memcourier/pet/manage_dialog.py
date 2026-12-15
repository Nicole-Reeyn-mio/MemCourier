"""Manage local registrations. No project or snapshot file is deleted here."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHeaderView, QMessageBox,
                               QTableWidget, QTableWidgetItem)

from ..config import ConfigError
from ..paths import check_path
from ..registry import (default_export_dir, registered_projects, set_default_export_dir,
                        set_publish, unregister_project)
from . import projects
from .project_ui import ProjectDialog, button, card, message, row
from .ui import error_text, label


class ManageDialog(ProjectDialog):
    def __init__(self, pet):
        super().__init__(pet, "管理已登记项目", "选择一个项目，管理本机登记与 Drive 发布权限。", "")
        self.resize(760, min(490, pet.screen().availableGeometry().height() - 46))
        panel, body = card()
        self.outer.addWidget(panel, 1)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["项目代号", "本地文件夹", "Drive 发布", "目录状态"])
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(44)
        head = self.table.horizontalHeader()
        head.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        head.setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 144)
        self.table.setColumnWidth(2, 96)
        self.table.setColumnWidth(3, 90)
        body.addWidget(self.table)
        self.open_button = button("打开目录", self.open_selected)
        self.toggle = button("", self.toggle_publish)
        self.remove = button("取消登记（移出列表）", self.remove_selected, "danger")
        body.addLayout(row(self.open_button, self.toggle, None, self.remove))
        self.notice = label()
        self.notice.setWordWrap(True)
        self.outer.addWidget(self.notice)
        self.outer.addLayout(row(button("修改默认同步目录…", self.choose_drive),
                                 button("刷新", lambda: self.refresh()), None,
                                 button("完成", self.accept, "main")))
        self.entries = []
        self.table.itemSelectionChanged.connect(self.selection_changed)
        self.refresh(pet.prefs.recent)

    def selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows and rows[0].row() < len(self.entries):
            return self.entries[rows[0].row()]
        return None

    def selection_changed(self):
        entry = self.selected()
        for action in (self.open_button, self.toggle, self.remove):
            action.setEnabled(entry is not None)
        self.toggle.setText("关闭 Drive 发布" if entry and entry.publish else "开启 Drive 发布")

    def refresh(self, preferred=""):
        self.table.setRowCount(0)
        self.entries = []
        try:
            self.entries = registered_projects(projects.registrations())
            message(self.notice, "开启发布后仍需手动导出快照。" if self.entries else
                    "暂无项目。右键桌宠，选择「接入新项目…」开始。")
        except (ConfigError, OSError) as exc:
            message(self.notice, error_text(exc), "alert")
        self.badge.setText(f"{len(self.entries)} 个项目")
        self.table.setRowCount(len(self.entries))
        selected = 0
        for index, entry in enumerate(self.entries):
            if entry.name == preferred:
                selected = index
            try:
                valid = check_path(entry.root, directory=True)
            except (ConfigError, OSError):
                valid = False
            for col, text in enumerate([entry.name, str(entry.root), "已开启" if entry.publish else "已关闭",
                                        "正常" if valid else "路径失效"]):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                if col == 2:
                    item.setForeground(QColor("#17745b" if entry.publish else "#77738b"))
                if not valid and col in (1, 3):
                    item.setForeground(QColor("#b23551"))
                self.table.setItem(index, col, item)
        if self.entries:
            self.table.selectRow(selected)
        self.selection_changed()

    def open_selected(self):
        entry = self.selected()
        if entry:
            try:
                projects.open_path(entry.root)
            except (ConfigError, OSError) as exc:
                message(self.notice, error_text(exc), "alert")

    def choose_drive(self):
        try:
            current = default_export_dir(projects.registrations())
            folder = QFileDialog.getExistingDirectory(
                self, "更改所有使用默认目录的项目的同步位置", str(current or ""))
            if folder:
                set_default_export_dir(Path(folder))
                message(self.notice, "默认同步目录已更新。已有快照保留在原位置。", "success")
        except (ConfigError, OSError) as exc:
            message(self.notice, error_text(exc), "alert")

    def toggle_publish(self):
        entry = self.selected()
        if entry:
            try:
                set_publish(entry.name, not entry.publish, expected=entry)
                self.refresh(entry.name)
            except (ConfigError, OSError) as exc:
                message(self.notice, error_text(exc), "alert")

    def remove_selected(self):
        entry = self.selected()
        if not entry:
            return
        answer = QMessageBox.question(
            self, "确认取消登记", f"确定将 {entry.name} 移出 MemCourier 列表吗？\n\n"
            "此操作仅删除本机登记记录，不会删除本地项目文件夹、.ai/STATE.md 或 Google Drive 上的文件。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            try:
                unregister_project(entry.name, expected=entry)
                self.refresh()
                message(self.notice, f"{entry.name} 已移出列表。本地文件和网盘快照均已保留。", "success")
            except (ConfigError, OSError) as exc:
                message(self.notice, error_text(exc), "alert")
