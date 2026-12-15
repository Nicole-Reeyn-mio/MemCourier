"""Preferences editor. Changes are applied as a single batch on Save."""

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
                               QHBoxLayout, QLineEdit, QPushButton, QSlider, QTabWidget,
                               QVBoxLayout, QWidget)

from .bubble import BubbleSample
from .fonts import bubble_font
from .skins import SKINS
from .sound import SoundPlayer
from .ui import STYLE, label


class SettingsDialog(QDialog):
    def __init__(self, prefs, player=None):
        super().__init__()
        self.prefs = prefs
        self.player = player or SoundPlayer(self)
        self.setWindowTitle("MemCourier · 外观与偏好")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, prefs.topmost)
        self.setStyleSheet(STYLE + """
            QLineEdit {background:white; padding:7px; border:1px solid #ddddea; border-radius:6px;}
            QTabWidget::pane {border:0; border-top:1px solid #ddddea;}
            QTabBar::tab {color:#65647a; padding:8px 18px; border-bottom:2px solid transparent;}
            QTabBar::tab:selected {color:#563ec6; border-bottom:2px solid #785fda; font-weight:600;}
        """)
        self.setMinimumWidth(464)
        box = QVBoxLayout(self)
        box.setContentsMargins(24, 22, 24, 22)
        box.setSpacing(12)
        box.addWidget(label("MemCourier · 外观与偏好", "heading"))
        self.tabs = QTabWidget()
        box.addWidget(self.tabs)
        appearance = QWidget()
        self.tabs.addTab(appearance, "桌宠外观")
        general = QVBoxLayout(appearance)
        general.setContentsMargins(0, 18, 0, 8)
        general.setSpacing(14)
        form = QFormLayout()
        form.setSpacing(14)
        general.addLayout(form)
        self.skin = QComboBox()
        for key, title in SKINS.items():
            self.skin.addItem(title, key)
        self.skin.setCurrentIndex(self.skin.findData(prefs.skin))
        form.addRow("表情皮肤", self.skin)
        self.folder = QLineEdit(prefs.custom_skin_dir)
        self.folder.setPlaceholderText("默认 ~/.config/memcourier/skin/")
        browse = QPushButton("浏览…")
        browse.clicked.connect(self.choose)
        row = QHBoxLayout()
        row.addWidget(self.folder)
        row.addWidget(browse)
        form.addRow("自定义目录", row)
        self.size_px = self.slider(form, "桌宠大小", 64, 180, prefs.size_px, " px")
        self.opacity = self.slider(form, "不透明度", 25, 100, round(prefs.opacity * 100), "%")
        self.checks = {}
        for field, caption in [("topmost", "保持桌宠置顶"), ("snap", "靠近屏幕边缘时吸附"),
                               ("breathe", "待机时轻柔呼吸"), ("passthrough", "提示气泡允许鼠标穿透")]:
            check = QCheckBox(caption)
            check.setChecked(getattr(prefs, field))
            general.addWidget(check)
            self.checks[field] = check
        general.addStretch()
        self.add_feedback_tab()
        bottom = QHBoxLayout()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        save = QPushButton("保存偏好")
        save.setObjectName("main")
        save.clicked.connect(self.accept)
        bottom.addWidget(cancel)
        bottom.addStretch()
        bottom.addWidget(save)
        box.addLayout(bottom)

    def add_feedback_tab(self):
        page = QWidget()
        self.tabs.addTab(page, "气泡与音效")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 16, 0, 8)
        layout.setSpacing(13)
        self.sample = BubbleSample()
        layout.addWidget(self.sample)
        form = QFormLayout()
        form.setSpacing(12)
        self.family = QComboBox()
        self.family.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.family.setMinimumContentsLength(20)
        self.family.addItem("默认可爱圆体", "")
        for family in QFontDatabase.families():
            if not family.startswith("@"):
                self.family.addItem(family, family)
        self.family.setCurrentIndex(max(0, self.family.findData(self.prefs.bubble_font_family)))
        form.addRow("气泡字体", self.family)
        self.points = self.slider(form, "气泡字号", 10, 18, self.prefs.bubble_font_size, " pt")
        self.family.currentIndexChanged.connect(self.update_sample)
        self.points.valueChanged.connect(self.update_sample)
        self.update_sample()
        layout.addLayout(form)
        row = QHBoxLayout()
        self.enabled = QCheckBox("启用音效")
        self.enabled.setChecked(self.prefs.sound_enabled)
        row.addWidget(self.enabled)
        row.addStretch()
        self.listen = QPushButton("试听")
        self.listen.clicked.connect(self.play_sample)
        row.addWidget(self.listen)
        layout.addLayout(row)
        volume_form = QFormLayout()
        self.volume = self.slider(volume_form, "音效音量", 0, 100, round(self.prefs.sound_volume * 100), "%")
        layout.addLayout(volume_form)
        self.enabled.toggled.connect(self.update_audio)
        self.volume.valueChanged.connect(self.update_audio)
        self.update_audio()
        layout.addStretch()

    def update_sample(self):
        self.sample.sample_font = bubble_font(self.family.currentData(), self.points.value())
        self.sample.update()

    def update_audio(self):
        active = self.enabled.isChecked()
        self.volume.setEnabled(active)
        self.listen.setEnabled(active and self.volume.value() > 0)
        if not self.listen.isEnabled():
            self.player.stop()

    def play_sample(self):
        self.player.play("poke", enabled=self.enabled.isChecked(), volume=self.volume.value()/100)

    def slider(self, form, title, low, high, value, unit):
        bar = QSlider(Qt.Horizontal)
        bar.setRange(low, high)
        shown = label(f"{value}{unit}")
        shown.setMinimumWidth(58)
        bar.setValue(value)
        bar.valueChanged.connect(lambda number: shown.setText(f"{number}{unit}"))
        row = QHBoxLayout()
        row.addWidget(bar)
        row.addWidget(shown)
        form.addRow(title, row)
        return bar

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, "选择五帧 PNG 所在目录", str(self.prefs.custom_path))
        if path:
            self.folder.setText(path)
            self.skin.setCurrentIndex(self.skin.findData("custom"))

    def preferences(self):
        return replace(self.prefs, skin=self.skin.currentData(),
                       custom_skin_dir=self.folder.text().strip(),
                       bubble_font_family=self.family.currentData(), bubble_font_size=self.points.value(),
                       sound_enabled=self.enabled.isChecked(), sound_volume=self.volume.value()/100,
                       opacity=self.opacity.value() / 100, size_px=self.size_px.value(),
                       **{k: v.isChecked() for k, v in self.checks.items()})
