"""AMM dialog widgets for Houdini, styled to match the AMM Launcher spec."""
import datetime
import subprocess
import sys

# Houdini ships PySide2 (H19/20) or PySide6 (H20.5+). Try both.
try:
    from PySide6 import QtCore, QtGui, QtWidgets
    QT_VERSION = 6
except ImportError:
    from PySide2 import QtCore, QtGui, QtWidgets
    QT_VERSION = 2

import hou


# ---- Palette (per tailwind spec) ----
C_BG = "#151413"   # dialog bg
C_LIST_BG = "#0d0d0d"   # list container bg
C_LABEL = "#926551"   # WORKFILE title + Save Increment bg
C_TEXT = "#e2e2e9"   # filename + button text + meta
C_BORDER = "#6b6b70"   # cancel button border
C_HOVER = "#1f1f22"   # row hover bg

F_BODY = "Inter, 'Segoe UI', Arial, sans-serif"
F_LABEL = "'Space Grotesk', Inter, 'Segoe UI', Arial, sans-serif"


def _reveal_in_file_manager(path):
    """Open the OS file manager with `path` selected."""
    p = str(path)
    try:
        if sys.platform.startswith("win"):
            # /select, highlights the file in Explorer (note the comma + no space)
            subprocess.Popen(["explorer", f"/select,{p}"])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", p])
        else:  # linux
            # most file managers don't accept a "select" arg; open the parent
            from pathlib import Path
            subprocess.Popen(["xdg-open", str(Path(p).parent)])
    except Exception as e:
        import hou
        hou.ui.displayMessage(f"Could not open file manager:\n{e}",
                              severity=hou.severityType.Warning, title="AMM")


def _set_palette_bg(widget, hex_color):
    """Solid bg via palette — does NOT cascade to children like stylesheet does."""
    pal = widget.palette()
    pal.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor(hex_color))
    widget.setPalette(pal)
    widget.setAutoFillBackground(True)


# Result codes returned by exec_()
SAVE_INCREMENT = 100
OPEN_FILE = 101
CANCEL = 0


class _WorkfileRow(QtWidgets.QWidget):
    """Single row. Right-click → emits openRequested(path)."""

    openRequested = QtCore.Signal(object)

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self._path = path
        self._hovered = False

    def enterEvent(self, e):
        self._hovered = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, event):
        if self._hovered:
            painter = QtGui.QPainter(self)
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            path = QtGui.QPainterPath()
            path.addRoundedRect(QtCore.QRectF(self.rect()), 4, 4)
            painter.fillPath(path, QtGui.QColor(C_HOVER))
        super().paintEvent(event)

    def contextMenuEvent(self, event):
        menu = QtWidgets.QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background: {C_BG};
                color: {C_TEXT};
                border: 1px solid {C_BORDER};
                border-radius: 4px;
                padding: 4px;
                font-family: {F_BODY};
                font-size: 12px;
            }}
            QMenu::item {{
                background: transparent;
                padding: 6px 18px;
                border-radius: 3px;
            }}
            QMenu::item:selected {{
                background: {C_LABEL};
                color: {C_TEXT};
            }}
        """)
        open_act = menu.addAction("Open")
        explorer_act = menu.addAction("Open in Explorer")
        exec_fn = getattr(menu, "exec", None) or menu.exec_
        chosen = exec_fn(event.globalPos())
        if chosen is open_act:
            self.openRequested.emit(self._path)
        elif chosen is explorer_act:
            _reveal_in_file_manager(self._path)
        event.accept()


class WorkFilesDialog(QtWidgets.QDialog):
    """Frameless rounded dialog matching the WORKFILE spec."""

    def __init__(self, files, parent=None):
        """files: list[(version_int, Path)] sorted by caller (newest first)."""
        super().__init__(parent or hou.qt.mainWindow())
        self.setWindowTitle("AMM - Work Files")
        self.setModal(True)
        self.resize(642, 481)
        self.setMinimumSize(420, 280)

        # Outer transparent → inner card holds the rounded bg
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        card = QtWidgets.QFrame()
        card.setObjectName("card")
        outer.addWidget(card)

        root = QtWidgets.QVBoxLayout(card)
        # px-2 py-6  → 8 horizontal, 24 vertical
        root.setContentsMargins(8, 24, 8, 24)
        root.setSpacing(20)  # gap-5

        # ---- Title row (h-8 px-5 py-2) ----
        title_w = QtWidgets.QWidget()
        title_w.setFixedHeight(32)
        title_l = QtWidgets.QHBoxLayout(title_w)
        title_l.setContentsMargins(20, 8, 20, 8)
        title_l.setSpacing(40)  # gap-10
        title = QtWidgets.QLabel("WORK FILES")
        title.setObjectName("title")
        title_l.addWidget(title)
        title_l.addStretch(1)
        root.addWidget(title_w)

        # ---- List card (bg #0d0d0d px-5 gap-3) ----
        # Spec is w-[600], left-aligned. We let it expand horizontally to follow
        # window resize while keeping the same internal padding.
        list_card = QtWidgets.QFrame()
        list_card.setObjectName("listCard")
        list_card.setMinimumWidth(360)
        list_card.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Expanding,
        )

        list_v = QtWidgets.QVBoxLayout(list_card)
        # right margin smaller because the scrollbar adds ~8px visual padding
        list_v.setContentsMargins(20, 12, 12, 12)
        list_v.setSpacing(0)

        scroll = QtWidgets.QScrollArea()
        scroll.setObjectName("scroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        # Use palette (NOT stylesheet) for the viewport bg — stylesheet would
        # cascade into the row widgets and make the QLabel children opaque,
        # which covers the row hover paint.
        _set_palette_bg(scroll.viewport(), C_LIST_BG)
        # Style the vertical scrollbar directly — dialog-level QSS doesn't
        # always reach into QScrollArea's internal scrollbar widget.
        scroll.verticalScrollBar().setStyleSheet(f"""
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 0;
                border: none;
            }}
            QScrollBar::handle:vertical {{
                background: {C_BORDER};
                border-radius: 3px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {C_LABEL};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0; background: transparent; border: none;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
        """)
        list_v.addWidget(scroll)

        rows_w = QtWidgets.QWidget()
        rows_w.setObjectName("rowsHost")
        _set_palette_bg(rows_w, C_LIST_BG)
        rows_v = QtWidgets.QVBoxLayout(rows_w)
        rows_v.setContentsMargins(0, 0, 0, 0)
        rows_v.setSpacing(12)  # gap-3
        for _v, p in files:
            rows_v.addWidget(self._make_row(p))
        if not files:
            empty = QtWidgets.QLabel("No .hip files in this task folder yet.")
            empty.setStyleSheet(
                f"color: {C_BORDER}; font-size: 11px; background: transparent;"
                " padding: 8px 0;")
            empty.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            rows_v.addWidget(empty)
        rows_v.addStretch(1)
        scroll.setWidget(rows_w)

        # Add list_card with horizontal padding matching the spec's outer px-2.
        # No centering — left-aligned so its left edge lines up with the title.
        list_wrap = QtWidgets.QHBoxLayout()
        list_wrap.setContentsMargins(12, 0, 12, 0)
        list_wrap.addWidget(list_card, 1)
        root.addLayout(list_wrap, 1)

        # ---- Button row (justify-end gap-5 px-2) ----
        btns_w = QtWidgets.QWidget()
        btns_l = QtWidgets.QHBoxLayout(btns_w)
        btns_l.setContentsMargins(8, 0, 8, 0)
        btns_l.setSpacing(20)  # gap-5
        btns_l.addStretch(1)

        save_btn = QtWidgets.QPushButton("Save Increment")
        save_btn.setObjectName("saveBtn")
        save_btn.setFixedSize(140, 32)
        save_btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(lambda: self.done(SAVE_INCREMENT))

        cancel_btn = QtWidgets.QPushButton("Cancel")
        cancel_btn.setObjectName("cancelBtn")
        cancel_btn.setFixedSize(120, 32)
        cancel_btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(lambda: self.done(CANCEL))

        btns_l.addWidget(save_btn)
        btns_l.addWidget(cancel_btn)
        root.addWidget(btns_w)

        self.setStyleSheet(self._build_qss())

        # Esc closes (QShortcut is in QtGui on PySide6, QtWidgets on PySide2)
        ShortcutCls = getattr(QtGui, "QShortcut", None) or QtWidgets.QShortcut
        ShortcutCls(QtGui.QKeySequence("Esc"), self,
                    activated=lambda: self.done(CANCEL))

    @property
    def chosen_path(self):
        return getattr(self, "_chosen_path", None)

    def _open_path(self, path):
        self._chosen_path = str(path)
        self.done(OPEN_FILE)

    def _make_row(self, path):
        """Row: filename | date | time | size  (h-8, gap-3). Right-click -> Open."""
        try:
            stat = path.stat()
            mtime = datetime.datetime.fromtimestamp(stat.st_mtime)
            date_s = mtime.strftime("%Y-%m-%d")
            time_s = mtime.strftime("%H:%M")
            size_s = f"{stat.st_size / (1024.0 * 1024.0):,.1f} MB"
        except OSError:
            date_s = time_s = size_s = "-"

        w = _WorkfileRow(path)
        w.setObjectName("row")
        w.setFixedHeight(32)
        w.openRequested.connect(self._open_path)

        lay = QtWidgets.QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)  # gap-3

        name = QtWidgets.QLabel(path.name)
        name.setObjectName("rowName")
        name.setFixedHeight(32)
        name.setAttribute(
            QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(name)
        lay.addStretch(1)

        for txt in (date_s, time_s, size_s):
            lbl = QtWidgets.QLabel(txt)
            lbl.setObjectName("rowMeta")
            lbl.setFixedHeight(32)
            lbl.setAttribute(
                QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            lay.addWidget(lbl)

        return w

    @staticmethod
    def _build_qss():
        return f"""
        QDialog {{
            background: {C_BG};
        }}
        QFrame#card {{
            background: {C_BG};
        }}
        QFrame#listCard {{
            background: {C_LIST_BG};
            border: none;
            border-radius: 4px;
        }}
        QScrollArea#scroll {{
            background: transparent;
            border: none;
        }}
        QWidget#rowsHost, QScrollArea#scroll, QScrollArea#scroll > QWidget > QWidget {{
            background: transparent;
        }}
        QLabel#title {{
            color: {C_LABEL};
            font-family: {F_LABEL};
            font-size: 17px;
            font-weight: 700;
            background: transparent;
        }}
        QLabel#rowName {{
            color: {C_TEXT};
            font-family: {F_BODY};
            font-size: 14px;
            font-weight: 400;
            background: transparent;
        }}
        QLabel#rowMeta {{
            color: {C_TEXT};
            font-family: {F_BODY};
            font-size: 12px;
            font-weight: 300;
            background: transparent;
        }}
        QPushButton#saveBtn {{
            background: {C_LABEL};
            color: {C_TEXT};
            border: none;
            border-radius: 6px;
            font-family: {F_BODY};
            font-size: 14px;
            font-weight: 500;
        }}
        QPushButton#saveBtn:hover {{
            background: #7d5645;
        }}
        QPushButton#cancelBtn {{
            background: transparent;
            color: {C_TEXT};
            border: 1px solid {C_BORDER};
            border-radius: 6px;
            font-family: {F_BODY};
            font-size: 14px;
            font-weight: 500;
        }}
        QPushButton#cancelBtn:hover {{
            border-color: {C_TEXT};
        }}
        QScrollBar:vertical {{
            background: transparent;
            width: 6px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background: {C_BORDER};
            border-radius: 3px;
            min-height: 20px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {C_LABEL};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: transparent;
        }}
        """
