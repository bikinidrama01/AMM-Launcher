from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMenu, QWidget

from ..styles import C_MUTED, C_TEXT, FS_MD
from ..widgets import Row, chevron_label, style_menu


class DCCRow(Row):
    def __init__(self, app, on_launch, on_edit, on_delete, launcher, parent=None):
        super().__init__(parent)
        self.app = app
        self.on_launch = on_launch
        self.launcher = launcher
        self.expanded = app["name"] in launcher.expanded_dccs

        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 12, 0)
        lay.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(16, 16)
        icon_lbl.setStyleSheet("background: transparent;")
        ip = app.get("icon", "")
        if ip and Path(ip).exists():
            pix = QPixmap(ip).scaled(
                16, 16, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            icon_lbl.setPixmap(pix)
        lay.addWidget(icon_lbl)

        name = QLabel(app.get("name", ""))
        name.setStyleSheet(f"color: {C_TEXT}; font-size: {FS_MD}px; background: transparent;")
        lay.addWidget(name)
        lay.addStretch(1)

        versions = app.get("versions", [])
        valid = [v for v in versions if v.get("path") and Path(v["path"]).exists()]

        if len(versions) > 1:
            grp = QWidget()
            grp.setStyleSheet("background: transparent;")
            gh = QHBoxLayout(grp)
            gh.setContentsMargins(0, 0, 0, 0)
            gh.setSpacing(4)
            count = QLabel(str(len(versions)))
            count.setStyleSheet(
                f"color: {C_MUTED}; font-size: {FS_MD}px; background: transparent;")
            self.chev = chevron_label(self.expanded, 16, C_MUTED)
            gh.addWidget(count)
            gh.addWidget(self.chev)
            lay.addWidget(grp)

        if not valid and versions:
            name.setStyleSheet(f"color: #4a4a4d; font-size: {FS_MD}px; background: transparent;")
            self.setEnabled(False)
        elif not versions:
            name.setStyleSheet(f"color: #4a4a4d; font-size: {FS_MD}px; background: transparent;")
            self.setEnabled(False)

        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda pos: self._menu(pos, on_edit, on_delete)
        )

    def _menu(self, pos, on_edit, on_delete):
        m = style_menu(QMenu(self))
        e = m.addAction("Edit")
        d = m.addAction("Delete")
        a = m.exec(self.mapToGlobal(pos))
        if a == e:
            on_edit(self.app)
        elif a == d:
            on_delete(self.app)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            versions = self.app.get("versions", [])
            valid = [v for v in versions if v.get("path") and Path(v["path"]).exists()]
            if len(valid) == 1:
                self.on_launch(self.app, valid[0])
            elif len(valid) > 1:
                now_expanded = self.app["name"] not in self.launcher.expanded_dccs
                self.launcher.toggle_dcc_expanded(self.app["name"], now_expanded)
        super().mousePressEvent(e)
