"""Reusable styled widgets: rows, toggles, separators, icon buttons."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon, QPainter, QColor, QTransform
from PyQt6.QtWidgets import QFrame, QLabel, QPushButton, QWidget

from . import styles as st
from .config import ICONS_DIR
from .styles import C_BORDER, C_LABEL, C_PANEL, C_TEXT, FS_MD


def hsep():
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet(f"color: {C_BORDER}; background: {C_BORDER};")
    f.setFixedHeight(1)
    return f


def vsep():
    f = QFrame()
    f.setFrameShape(QFrame.Shape.VLine)
    f.setStyleSheet(f"color: {C_BORDER}; background: {C_BORDER};")
    f.setFixedWidth(1)
    return f


class SectionLabel(QLabel):
    """Section header label. variant='sidebar' uses pl-2 pr-3, 'panel' uses px-5 py-2."""

    def __init__(self, text, variant="sidebar"):
        super().__init__(text)
        self.setStyleSheet(
            f"color: {C_LABEL}; font-size: {FS_MD}px; font-weight: 500;"
            f" font-family: '{st.F_LABEL}'; background: transparent;")
        self.setFixedHeight(32)
        if variant == "panel":
            self.setContentsMargins(20, 8, 20, 8)
        else:
            self.setContentsMargins(8, 0, 12, 0)


def _tinted_pixmap(svg_path, w, h, color):
    pix = QPixmap(svg_path).scaled(
        w, h, Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(pix.size())
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.drawPixmap(0, 0, pix)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(out.rect(), QColor(color))
    p.end()
    return out


def chevron_label(expanded, size=16, color=None):
    """back.svg rotated to look like › when collapsed, ⌄ when expanded."""
    lbl = QLabel()
    lbl.setFixedSize(size, size)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    icon_path = ICONS_DIR / "back.svg"
    if icon_path.exists():
        pix = QPixmap(str(icon_path)).scaled(
            size, size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        if color:
            tinted = QPixmap(pix.size())
            tinted.fill(Qt.GlobalColor.transparent)
            p = QPainter(tinted)
            p.drawPixmap(0, 0, pix)
            p.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_SourceIn)
            p.fillRect(tinted.rect(), QColor(color))
            p.end()
            pix = tinted
        angle = 270 if expanded else 180
        pix = pix.transformed(QTransform().rotate(angle),
                              Qt.TransformationMode.SmoothTransformation)
        lbl.setPixmap(pix)
    lbl.setStyleSheet("background: transparent; border: none;")
    return lbl


def icon_button(svg_name, size=20, color=None):
    btn = QPushButton()
    btn.setFlat(True)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFixedSize(size, size)
    icon_path = ICONS_DIR / svg_name
    if icon_path.exists():
        if color:
            d = int(size * 0.85)
            btn.setIcon(QIcon(_tinted_pixmap(str(icon_path), d, d, color)))
        else:
            btn.setIcon(QIcon(str(icon_path)))
        btn.setIconSize(btn.size() * 0.85)
    btn.setStyleSheet(
        "QPushButton { background: transparent; border: none; }"
        "QPushButton:hover { background: rgba(255,255,255,0.04); border-radius: 4px; }"
    )
    return btn


class Toggle(QWidget):
    """Small pill switch with on/off state."""

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(32, 18)
        self._checked = checked
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def isChecked(self):
        return self._checked

    def setChecked(self, v):
        self._checked = bool(v)
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._checked = not self._checked
            self.update()
        super().mousePressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QColor(C_LABEL) if self._checked else QColor(C_BORDER)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(0, 0, self.width(), self.height(),
                          self.height() / 2, self.height() / 2)
        d = self.height() - 4
        x = self.width() - d - 2 if self._checked else 2
        p.setBrush(QColor("#e8d8c8" if self._checked else "#9e9ea3"))
        p.drawEllipse(x, 2, d, d)


class Row(QWidget):
    """A clickable row. variant='sidebar' (border+rounded) | 'flat' (full-width fill)."""

    def __init__(self, parent=None, variant="sidebar"):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFixedHeight(32)
        self._selected = False
        self._hovered = False
        self._variant = variant
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style()

    def set_selected(self, sel):
        self._selected = sel
        self._update_style()

    def enterEvent(self, e):
        self._hovered = True
        self._update_style()

    def leaveEvent(self, e):
        self._hovered = False
        self._update_style()

    def _update_style(self):
        if self._variant == "flat":
            if self._selected:
                self.setStyleSheet(f"Row {{ background: {C_PANEL}; }}")
            elif self._hovered:
                self.setStyleSheet("Row { background: #1a1a1c; }")
            else:
                self.setStyleSheet("Row { background: transparent; }")
        else:
            if self._selected:
                self.setStyleSheet(
                    f"Row {{ background: {C_PANEL}; border: 1px solid {C_BORDER}; border-radius: 6px; }}"
                )
            elif self._hovered:
                self.setStyleSheet(
                    f"Row {{ background: #1a1a1c; border-radius: 6px; }}"
                )
            else:
                self.setStyleSheet(
                    "Row { background: transparent; border-radius: 6px; }")


def style_menu(menu):
    """Apply the standard popup-menu stylesheet."""
    menu.setStyleSheet(
        f"QMenu {{ background: {C_PANEL}; color: {C_TEXT};"
        f" border: 1px solid {C_BORDER}; padding: 4px; }}"
        f"QMenu::item {{ padding: 6px 16px; }}"
        f"QMenu::item:selected {{ background: {C_BORDER}; }}")
    return menu
