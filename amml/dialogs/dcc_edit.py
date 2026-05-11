from PyQt6.QtCore import QSize, QTimer
from PyQt6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
)

from ..styles import C_ACCENT, C_BORDER, C_TEXT, FS_MD
from ..widgets import icon_button
from .base import BaseFormDialog


class DCCEditDialog(BaseFormDialog):
    TITLE = "DCC EDIT"

    def __init__(self, app=None, parent=None):
        super().__init__(parent)
        self.app = app or {"name": "", "icon": "", "versions": []}

        self.name = QLineEdit(self.app.get("name", ""))
        self.name.setPlaceholderText("Application name...")
        self.icon = QLineEdit(self.app.get("icon", ""))
        self.icon.setPlaceholderText("Icon path...")

        self._add_field_row("App Name", self.name)
        self._rows_layout.addWidget(self._icon_row())

        # versions block: header + rows
        ver_block = QVBoxLayout()
        ver_block.setSpacing(12)
        ver_block.setContentsMargins(0, 0, 0, 0)

        vh_w = QWidget()
        vh = QHBoxLayout(vh_w)
        vh.setContentsMargins(0, 0, 0, 0)
        vh.setSpacing(0)
        vh_lbl = QLabel("App Version")
        vh_lbl.setFixedWidth(120)
        vh_lbl.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_MD}px; background: transparent;")
        vh.addWidget(vh_lbl)
        vh.addStretch(1)
        add_btn = QPushButton("add version +")
        add_btn.setFixedHeight(32)
        add_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {C_TEXT}; border: none;"
            f" text-decoration: underline; font-size: {FS_MD}px; padding: 0 6px; }}"
            f"QPushButton:hover {{ color: {C_ACCENT}; }}")
        add_btn.clicked.connect(lambda: self._add_version_row("", ""))
        vh.addWidget(add_btn)
        ver_block.addWidget(vh_w)

        self.versions_layout = QVBoxLayout()
        self.versions_layout.setSpacing(12)
        self.versions_layout.setContentsMargins(0, 0, 0, 0)
        ver_block.addLayout(self.versions_layout)
        self._version_rows = []

        self._rows_layout.addLayout(ver_block)

        for v in self.app.get("versions", []):
            self._add_version_row(v.get("version", ""), v.get("path", ""))

        self._finish()

    def _icon_row(self):
        w = QWidget()
        w.setFixedHeight(32)
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        lbl = QLabel("App Icon")
        lbl.setFixedWidth(120)
        lbl.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_MD}px; background: transparent;")
        h.addWidget(lbl)

        field_w = QWidget()
        field_w.setObjectName("fldIcon")
        field_w.setStyleSheet(
            f"QWidget#fldIcon {{ border-bottom: 1px solid {C_BORDER}; }}")
        fl = QHBoxLayout(field_w)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(10)
        self.icon.setStyleSheet(self.icon.styleSheet() + " border: none;")
        fl.addWidget(self.icon, 1)
        browse = icon_button("folder.svg", 20)
        browse.clicked.connect(self._browse_icon)
        fl.addWidget(browse)
        h.addWidget(field_w, 1)
        return w

    def _add_version_row(self, version, path):
        row_w = QWidget()
        row_w.setFixedHeight(32)
        row = QHBoxLayout(row_w)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        left_w = QWidget()
        left_w.setFixedWidth(120)
        ll = QHBoxLayout(left_w)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(12)
        rm = icon_button("close.svg", 24)
        rm.setIconSize(QSize(12, 12))
        rm.setStyleSheet(
            "QPushButton { background: #742e2e; border: none; border-radius: 4px; }"
            "QPushButton:hover { background: #8a3838; }")
        ll.addWidget(rm)
        ver = QLineEdit(version)
        ver.setPlaceholderText("Version...")
        ver_w = QWidget()
        ver_w.setStyleSheet(
            f"QWidget {{ border-bottom: 1px solid {C_BORDER}; }}")
        vl = QHBoxLayout(ver_w)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(0)
        ver.setStyleSheet(ver.styleSheet() + " border: none;")
        vl.addWidget(ver)
        ll.addWidget(ver_w, 1)
        row.addWidget(left_w)

        right_w = QWidget()
        right_w.setObjectName("fldExe")
        right_w.setStyleSheet(
            f"QWidget#fldExe {{ border-bottom: 1px solid {C_BORDER}; }}")
        rl = QHBoxLayout(right_w)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(10)
        path_edit = QLineEdit(path)
        path_edit.setPlaceholderText("Exe path...")
        path_edit.setStyleSheet(path_edit.styleSheet() + " border: none;")
        rl.addWidget(path_edit, 1)
        browse = icon_button("folder.svg", 20)
        browse.clicked.connect(lambda: self._browse_exe(path_edit))
        rl.addWidget(browse)
        row.addWidget(right_w, 1)

        self.versions_layout.addWidget(row_w)
        entry = (row_w, ver, path_edit)
        self._version_rows.append(entry)
        rm.clicked.connect(lambda: self._remove_row(entry))

    def _remove_row(self, entry):
        container, _, _ = entry
        container.setParent(None)
        container.deleteLater()
        self._version_rows.remove(entry)

        def _shrink():
            self.layout().activate()
            self.setMinimumSize(0, 0)
            self.resize(600, self.sizeHint().height())
        QTimer.singleShot(0, _shrink)

    def _browse_icon(self):
        f, _ = QFileDialog.getOpenFileName(
            self, "Icon", "", "Images (*.png *.jpg *.svg *.ico)")
        if f:
            self.icon.setText(f)

    def _browse_exe(self, line):
        f, _ = QFileDialog.getOpenFileName(
            self, "Executable", "", "Executables (*.exe);;All Files (*)")
        if f:
            line.setText(f)

    def values(self):
        versions = []
        for _, ver, path in self._version_rows:
            v = ver.text().strip()
            p = path.text().strip()
            if v or p:
                versions.append({"version": v, "path": p})
        return {
            "name": self.name.text().strip(),
            "icon": self.icon.text().strip(),
            "versions": versions,
        }
