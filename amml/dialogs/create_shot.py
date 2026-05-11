from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QSpinBox, QWidget

from .. import styles as st
from ..styles import C_TEXT, FS_MD
from .base import BaseFormDialog


_SPINBOX_STYLE = """
QSpinBox {
    background: transparent; border: none;
    color: %(text)s; font-size: %(fs)dpx; padding: 0 8px;
}
QSpinBox::up-button, QSpinBox::down-button { width: 0; height: 0; }
""" % {"text": C_TEXT, "fs": FS_MD}


class CreateShotDialog(BaseFormDialog):
    """Create new shot with metadata, or edit an existing shot's metadata."""

    TITLE = "CREATE NEW SHOT"
    ROWS_MARGINS = (20, 0, 20, 0)

    FIELDS = [
        ("FPS", "fps", 24),
        ("Frame Start", "frame_start", 1001),
        ("Frame End", "frame_end", 1001),
        ("Handles Start", "handles_start", 0),
        ("Handles End", "handles_end", 0),
        ("Resolution Height", "resolution_height", 1080),
        ("Resolution Width", "resolution_width", 1920),
    ]

    def __init__(self, parent=None, defaults=None, shot_name=None):
        # When shot_name is provided, the dialog runs in "edit" mode.
        self._edit_mode = shot_name is not None
        if self._edit_mode:
            self.TITLE = "EDIT SHOT METADATA"
        super().__init__(parent, extra_style=_SPINBOX_STYLE)
        defaults = defaults or {}

        # SET METADATA header
        meta_w = QWidget()
        meta_w.setFixedHeight(32)
        meta_l = QHBoxLayout(meta_w)
        meta_l.setContentsMargins(0, 0, 0, 0)
        meta_l.setSpacing(0)
        meta = QLabel("SET METADATA")
        meta.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_MD}px; font-weight: 700;"
            f" background: transparent; font-family: '{st.F_LABEL}';")
        meta_l.addWidget(meta)
        meta_l.addStretch(1)
        self._rows_layout.addWidget(meta_w)

        self.shot_name = QLineEdit()
        self.shot_name.setPlaceholderText("Shot name...")
        if self._edit_mode:
            self.shot_name.setText(shot_name)
            self.shot_name.setReadOnly(True)
        self._add_field_row("Shot Name", self.shot_name)

        self._fields = {}
        for label_text, key, default in self.FIELDS:
            sp = QSpinBox()
            sp.setRange(0, 999999)
            sp.setValue(int(defaults.get(key, default)))
            sp.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
            self._fields[key] = sp
            self._add_field_row(label_text, sp)

        self._finish()

    def values(self):
        return {k: f.value() for k, f in self._fields.items()}

    def shot(self):
        return self.shot_name.text().strip()
