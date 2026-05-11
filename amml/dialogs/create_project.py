from PyQt6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QSpinBox, QWidget
)

from ..styles import C_BORDER, C_TEXT, FS_MD
from ..widgets import Toggle, icon_button
from .base import BaseFormDialog


_SPINBOX_STYLE = """
QSpinBox {
    background: transparent; border: none;
    color: %(text)s; font-size: %(fs)dpx; padding: 0 8px;
}
QSpinBox::up-button, QSpinBox::down-button { width: 0; height: 0; }
""" % {"text": C_TEXT, "fs": FS_MD}


class CreateProjectDialog(BaseFormDialog):
    TITLE = "CREATE NEW PROJECT"

    def __init__(self, root_folder, parent=None):
        super().__init__(parent, extra_style=_SPINBOX_STYLE)
        self.root_folder = root_folder

        self.name = QLineEdit()
        self.name.setPlaceholderText("Project name...")
        self.code = QLineEdit()
        self.code.setPlaceholderText("Project code...")
        self.folder = QLineEdit(root_folder + "\\" if root_folder else "")
        self.fps = QSpinBox()
        self.fps.setRange(1, 240)
        self.fps.setValue(24)
        self.fps.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.advanced = Toggle(False)

        self._add_field_row("Project Name", self.name)
        self._add_field_row("Project Code", self.code)
        self._rows_layout.addWidget(self._folder_row())
        self._add_field_row("FPS", self.fps)

        self._finish()

    def _folder_row(self):
        w = QWidget()
        w.setFixedHeight(32)
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        lbl = QLabel("Project Folder")
        lbl.setFixedWidth(120)
        lbl.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_MD}px; background: transparent;")
        h.addWidget(lbl)

        field_w = QWidget()
        field_w.setObjectName("fldFolder")
        field_w.setStyleSheet(
            f"QWidget#fldFolder {{ border-bottom: 1px solid {C_BORDER}; }}")
        fl = QHBoxLayout(field_w)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(10)
        self.folder.setStyleSheet(self.folder.styleSheet() + " border: none;")
        fl.addWidget(self.folder, 1)
        browse = icon_button("folder.svg", 20)
        browse.clicked.connect(self._browse)
        fl.addWidget(browse)
        h.addWidget(field_w, 1)

        adv_lbl = QLabel("Advanced folders")
        adv_lbl.setStyleSheet(
            f"color: #b3b3b3; font-size: {FS_MD}px; background: transparent;")
        h.addWidget(adv_lbl)
        h.addWidget(self.advanced)
        return w

    def _browse(self):
        d = QFileDialog.getExistingDirectory(
            self, "Project Folder", self.root_folder or "")
        if d:
            self.folder.setText(d)

    def values(self):
        return {
            "name": self.name.text().strip(),
            "code": self.code.text().strip(),
            "folder": self.folder.text().strip(),
            "fps": self.fps.value(),
            "advanced": self.advanced.isChecked(),
        }
