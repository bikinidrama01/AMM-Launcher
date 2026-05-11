"""Shared scaffolding for the launcher's modal dialogs.

All five dialogs use the same outer layout, title row, label/field row
pattern, and Save/Cancel button block. BaseFormDialog owns those pieces;
subclasses fill in `_build_rows()` and call `_finish()` once.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
)

from .. import styles as st
from ..styles import C_ACCENT, C_BG, C_BORDER, C_LABEL, C_TEXT, FS_MD, FS_XL


_DIALOG_BASE_STYLE = """
QDialog {{ background: {bg}; }}
QLabel {{ color: {text}; font-size: {fs_md}px; background: transparent; }}
QLineEdit {{
    background: transparent; border: none;
    color: {text}; font-size: {fs_md}px; padding: 0 8px;
}}
"""


def base_dialog_stylesheet(extra=""):
    """Return the dialog stylesheet, optionally appending widget-specific rules."""
    return _DIALOG_BASE_STYLE.format(
        bg=C_BG, text=C_TEXT, fs_md=FS_MD,
    ) + extra


def make_field_row(label_text, field, label_width=120):
    """Label on the left, field with a bottom border on the right."""
    w = QWidget()
    w.setFixedHeight(32)
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(12)
    lbl = QLabel(label_text)
    lbl.setFixedWidth(label_width)
    lbl.setStyleSheet(
        f"color: {C_TEXT}; font-size: {FS_MD}px; background: transparent;")
    h.addWidget(lbl)
    field_w = QWidget()
    field_w.setStyleSheet(
        f"QWidget {{ border-bottom: 1px solid {C_BORDER}; }}")
    fl = QHBoxLayout(field_w)
    fl.setContentsMargins(0, 0, 0, 0)
    fl.setSpacing(0)
    field.setStyleSheet(field.styleSheet() + " border: none;")
    fl.addWidget(field)
    h.addWidget(field_w, 1)
    return w


def make_button_row(save_callback, cancel_callback,
                    save_label="Save", cancel_label="Cancel"):
    btns_w = QWidget()
    btns = QHBoxLayout(btns_w)
    btns.setContentsMargins(8, 0, 8, 0)
    btns.setSpacing(20)
    btns.addStretch(1)
    save = QPushButton(save_label)
    save.setFixedSize(100, 32)
    save.setCursor(Qt.CursorShape.PointingHandCursor)
    save.setStyleSheet(
        f"QPushButton {{ background: {C_LABEL}; color: {C_TEXT}; border-radius: 4px;"
        f" font-size: {FS_MD}px; font-weight: 500; }}"
        f"QPushButton:hover {{ background: {C_ACCENT}; color: white; }}")
    save.clicked.connect(save_callback)
    cancel = QPushButton(cancel_label)
    cancel.setFixedSize(100, 32)
    cancel.setCursor(Qt.CursorShape.PointingHandCursor)
    cancel.setStyleSheet(
        f"QPushButton {{ background: transparent; color: {C_TEXT};"
        f" font-size: {FS_MD}px; font-weight: 500; text-decoration: underline; border: none; }}"
        f"QPushButton:hover {{ color: {C_ACCENT}; }}")
    cancel.clicked.connect(cancel_callback)
    btns.addWidget(save)
    btns.addWidget(cancel)
    return btns_w


def make_title_row(title_text):
    """Header row with the title in section-label style."""
    w = QWidget()
    w.setFixedHeight(32)
    h = QHBoxLayout(w)
    h.setContentsMargins(20, 8, 20, 8)
    h.setSpacing(40)
    lbl = QLabel(title_text)
    lbl.setStyleSheet(
        f"color: {C_LABEL}; font-size: {FS_XL}px; font-weight: 500;"
        f" font-family: '{st.F_LABEL}'; background: transparent;")
    h.addWidget(lbl)
    h.addStretch(1)
    return w


class BaseFormDialog(QDialog):
    """Outer layout + title + rows wrapper + button block.

    Subclasses override `_build_rows(rows_layout)` to add fields, and may
    pass `extra_style` to inject QSpinBox/QComboBox tweaks.
    """

    TITLE = ""
    ROWS_MARGINS = (32, 0, 20, 0)  # (left, top, right, bottom)

    def __init__(self, parent=None, extra_style=""):
        super().__init__(parent)
        self.setWindowTitle(self.TITLE.title() if self.TITLE else "")
        self.setModal(True)
        self.setFixedWidth(600)
        self.setStyleSheet(base_dialog_stylesheet(extra_style))

        self._outer = QVBoxLayout(self)
        self._outer.setContentsMargins(8, 24, 8, 24)
        self._outer.setSpacing(32)

        self._form_section = QVBoxLayout()
        self._form_section.setSpacing(12)
        self._form_section.setContentsMargins(0, 0, 0, 0)
        self._form_section.addWidget(make_title_row(self.TITLE))

        rows_w = QWidget()
        self._rows_layout = QVBoxLayout(rows_w)
        self._rows_layout.setContentsMargins(*self.ROWS_MARGINS)
        self._rows_layout.setSpacing(12)
        self._form_section.addWidget(rows_w)
        self._outer.addLayout(self._form_section)

    def _finish(self):
        """Append the Save/Cancel button block. Call after `_build_rows`."""
        self._outer.addWidget(make_button_row(self.accept, self.reject))

    def _add_field_row(self, label_text, field, label_width=120):
        row = make_field_row(label_text, field, label_width=label_width)
        self._rows_layout.addWidget(row)
        return row
