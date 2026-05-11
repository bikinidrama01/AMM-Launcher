from PyQt6.QtCore import QSize, QTimer
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
)

from ..config import ICONS_DIR
from .. import styles as st
from ..styles import C_ACCENT, C_BORDER, C_PANEL, C_TEXT, FS_MD
from ..widgets import icon_button
from .base import BaseFormDialog


def _combo_extra_style():
    dropdown_url = (ICONS_DIR / "dropdown.svg").as_posix()
    return f"""
QComboBox {{
    background: transparent; border: none; color: {C_TEXT};
    font-size: {FS_MD}px; padding: 0 24px 0 8px;
}}
QComboBox::drop-down {{
    border: none; width: 16px;
    subcontrol-position: right center; padding-right: 4px;
}}
QComboBox::down-arrow {{ image: url({dropdown_url}); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{
    background: {C_PANEL}; color: {C_TEXT};
    border: 1px solid {C_BORDER}; selection-background-color: {C_BORDER};
}}
"""


class EditTasksDialog(BaseFormDialog):
    """Edit per-shot task list. Each row: name + type from dropdown."""

    TITLE = "EDIT TASK"

    def __init__(self, parent=None, tasks=None, task_types=None):
        super().__init__(parent, extra_style=_combo_extra_style())
        self._task_types = task_types or []

        # column header row
        header_w = QWidget()
        header_w.setFixedHeight(32)
        hh = QHBoxLayout(header_w)
        hh.setContentsMargins(0, 0, 0, 0)
        hh.setSpacing(12)
        lh = QLabel("TASK NAME")
        lh.setFixedWidth(280)
        lh.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_MD}px; font-weight: 700;"
            f" background: transparent; font-family: '{st.F_LABEL}';")
        hh.addWidget(lh)
        rh = QLabel("TASK TYPE")
        rh.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_MD}px; font-weight: 700;"
            f" background: transparent; font-family: '{st.F_LABEL}';")
        hh.addWidget(rh, 1)
        add_btn = QPushButton("add task +")
        add_btn.setFixedHeight(32)
        add_btn.setCursor(self.cursor())
        add_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {C_TEXT}; border: none;"
            f" text-decoration: underline; font-size: {FS_MD}px; padding: 0 6px; }}"
            f"QPushButton:hover {{ color: {C_ACCENT}; }}")
        add_btn.clicked.connect(lambda: self._add_row("", ""))
        hh.addWidget(add_btn)
        self._rows_layout.addWidget(header_w)

        self.rows_layout = QVBoxLayout()
        self.rows_layout.setSpacing(12)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.addLayout(self.rows_layout)
        self._task_rows = []

        for t in (tasks or []):
            self._add_row(t.get("name", ""), t.get("type", ""))

        self._finish()

    def _add_row(self, name, type_):
        row_w = QWidget()
        row_w.setFixedHeight(32)
        row = QHBoxLayout(row_w)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        # left: delete + name field, fixed 280px
        left_w = QWidget()
        left_w.setFixedWidth(280)
        ll = QHBoxLayout(left_w)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(12)
        rm = icon_button("close.svg", 24)
        rm.setIconSize(QSize(12, 12))
        rm.setStyleSheet(
            "QPushButton { background: #742e2e; border: none; border-radius: 4px; }"
            "QPushButton:hover { background: #8a3838; }")
        ll.addWidget(rm)
        name_edit = QLineEdit(name)
        name_edit.setPlaceholderText("taskName...")
        name_w = QWidget()
        name_w.setStyleSheet(
            f"QWidget {{ border-bottom: 1px solid {C_BORDER}; }}")
        nl = QHBoxLayout(name_w)
        nl.setContentsMargins(0, 0, 0, 0)
        nl.setSpacing(0)
        name_edit.setStyleSheet(name_edit.styleSheet() + " border: none;")
        nl.addWidget(name_edit)
        ll.addWidget(name_w, 1)
        row.addWidget(left_w)

        type_w = QWidget()
        type_w.setObjectName("ttype")
        type_w.setStyleSheet(
            f"QWidget#ttype {{ border-bottom: 1px solid {C_BORDER}; }}")
        tl = QHBoxLayout(type_w)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(0)
        combo = QComboBox()
        combo.setEditable(False)
        combo.addItem("taskType...")
        combo.addItems(self._task_types)
        if type_ and type_ in self._task_types:
            combo.setCurrentText(type_)
        else:
            combo.setCurrentIndex(0)
        tl.addWidget(combo)
        row.addWidget(type_w, 1)

        self.rows_layout.addWidget(row_w)
        entry = (row_w, name_edit, combo)
        self._task_rows.append(entry)
        rm.clicked.connect(lambda: self._remove(entry))

    def _remove(self, entry):
        container, _, _ = entry
        container.setParent(None)
        container.deleteLater()
        self._task_rows.remove(entry)

        def _shrink():
            self.layout().activate()
            self.setMinimumSize(0, 0)
            self.resize(600, self.sizeHint().height())
        QTimer.singleShot(0, _shrink)

    def values(self):
        out = []
        for _, name_edit, combo in self._task_rows:
            n = name_edit.text().strip()
            t = combo.currentText() if combo.currentIndex() > 0 else ""
            if n:
                out.append({"name": n, "type": t})
        return out
