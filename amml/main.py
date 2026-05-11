"""Launcher main window — sidebar + folder/task panel + DCC panel."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PyQt6.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve, QTimer
from PyQt6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout, QInputDialog,
    QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton,
    QScrollArea, QSplitter, QVBoxLayout, QWidget
)
from PyQt6.QtGui import QKeySequence, QShortcut

from .config import (
    ADVANCED_FOLDERS, BASE_FOLDERS, BLENDER_PLUGIN_DIR, CONFIG_PATH,
    DEFAULT_COLLECTIONS, HOUDINI_PLUGIN_DIR, TASK_DEFAULTS_PATH, load_apps,
    load_config, load_json, load_project_meta, save_apps, save_json,
    save_project_meta,
)
from .dialogs import (
    CreateAssetDialog, CreateAssetTypeDialog, CreateCollectionDialog,
    CreateProjectDialog, CreateSequenceDialog, CreateShotDialog,
    DCCEditDialog, EditTasksDialog,
)
from .panels.dcc_row import DCCRow
from . import styles as st
from .styles import (
    C_ACCENT, C_BG, C_BORDER, C_LABEL, C_MUTED, C_PANEL, C_TEXT, C_TITLE_BIG,
    FS_LG, FS_MD, FS_SM, FS_TITLE, FS_XL, FS_XS,
    apply_resolved_fonts, ensure_fonts,
)
from .widgets import (
    Row, SectionLabel, chevron_label, icon_button, style_menu, vsep,
)


class Launcher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AMM Launcher")
        self.resize(1200, 800)
        self.setStyleSheet(
            f"QMainWindow {{ background: {C_BG}; }}"
            f" QWidget {{ background: {C_BG}; color: {C_TEXT};"
            f" font-family: '{st.F_BODY}', 'Segoe UI', Arial; }}")

        self.config = load_config()
        self.apps = load_apps()
        self.projects = []
        self.current_project = None
        self.current_shot_path = None
        self.current_task = None
        self.expanded_dccs = set()

        self._search_debounce = QTimer(self)
        self._search_debounce.setSingleShot(True)
        self._search_debounce.setInterval(200)
        self._search_debounce.timeout.connect(self._refresh_project_list)

        self._folder_filter_debounce = QTimer(self)
        self._folder_filter_debounce.setSingleShot(True)
        self._folder_filter_debounce.setInterval(200)
        self._folder_filter_debounce.timeout.connect(self._refresh_main_panel)

        self._build_ui()

        if not self.config.get("root_folder"):
            self._prompt_root()
        else:
            self.refresh_projects()

    # ---------- ui build ----------
    def _build_ui(self):
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(1)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setStyleSheet(
            f"QSplitter::handle {{ background: {C_BORDER}; }}"
            f"QSplitter::handle:hover {{ background: {C_ACCENT}; }}")
        self.setCentralWidget(self.splitter)
        root = self.splitter

        # left sidebar
        self.left = QWidget()
        self.left.setMinimumWidth(220)
        ll = QVBoxLayout(self.left)
        ll.setContentsMargins(16, 20, 16, 16)
        ll.setSpacing(20)

        # search
        search_row = QHBoxLayout()
        search_row.setContentsMargins(0, 0, 0, 0)
        search_row.setSpacing(8)
        search_wrap = QWidget()
        search_wrap.setObjectName("searchWrap")
        search_wrap.setFixedHeight(34)
        search_wrap.setStyleSheet(
            f"#searchWrap {{ background: {C_PANEL}; border: 1px solid {C_BORDER}; border-radius: 8px; }}"
            f"#searchWrap QLabel, #searchWrap QLineEdit {{ background: transparent; border: none; }}")
        sh = QHBoxLayout(search_wrap)
        sh.setContentsMargins(12, 9, 12, 9)
        sh.setSpacing(8)
        sicon = QLabel("⌕")
        sicon.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_LG}px; background: transparent;")
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search projects...")
        self.search.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: none; color: {C_TEXT}; font-size: {FS_MD}px; }}"
            f"QLineEdit::placeholder {{ color: {C_MUTED}; }}")
        self.search.textChanged.connect(self._search_debounce.start)
        self._wire_esc_clear(self.search)
        ctrlf = QLabel("CTRL+SHIFT+F")
        ctrlf.setStyleSheet(
            f"color: {C_MUTED}; font-size: {FS_XS}px; background: transparent; border: none;")
        sh.addWidget(sicon)
        sh.addWidget(self.search, 1)
        sh.addWidget(ctrlf)

        sc = QShortcut(QKeySequence("Ctrl+F"), self)
        sc.activated.connect(
            lambda: (self.folder_filter.setFocus(), self.folder_filter.selectAll()))
        sc_ps = QShortcut(QKeySequence("Ctrl+Shift+F"), self)
        sc_ps.activated.connect(
            lambda: (self.search.setFocus(), self.search.selectAll()))
        refresh_btn = QPushButton("⟳")
        refresh_btn.setFixedSize(34, 34)
        refresh_btn.setToolTip("Refresh projects")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet(
            f"QPushButton {{ background: {C_PANEL}; border: 1px solid {C_BORDER};"
            f" border-radius: 8px; color: {C_TEXT}; font-size: {FS_XL}px; }}"
            f"QPushButton:hover {{ color: {C_ACCENT}; }}"
        )
        refresh_btn.clicked.connect(self.refresh_projects)
        search_row.addWidget(search_wrap, 1)
        search_row.addWidget(refresh_btn)
        search_container = QWidget()
        search_container.setLayout(search_row)
        ll.addWidget(search_container)

        # collections
        self.coll_section = QVBoxLayout()
        self.coll_section.setSpacing(0)
        coll_wrap = QWidget()
        coll_wrap.setLayout(self.coll_section)
        ll.addWidget(coll_wrap)

        # projects list
        self.proj_section = QVBoxLayout()
        self.proj_section.setSpacing(0)
        proj_wrap = QWidget()
        proj_wrap.setLayout(self.proj_section)
        ll.addWidget(proj_wrap)
        ll.addStretch(1)

        settings_btn = QPushButton("⚙ Set Root Folder")
        settings_btn.setStyleSheet(
            f"background: transparent; color: {C_MUTED}; border: none; text-align: left; font-size: {FS_SM}px;")
        settings_btn.clicked.connect(self._prompt_root)
        ll.addWidget(settings_btn)

        root.addWidget(self.left)

        # middle area: title + folder tree + task list
        self.middle = QWidget()
        ml = QVBoxLayout(self.middle)
        ml.setContentsMargins(0, 32, 0, 16)
        ml.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(20, 0, 20, 0)
        title_row.setSpacing(0)
        self.title_row_w = QWidget()
        self.title_row_w.setFixedHeight(32)
        self.title_row_w.setLayout(title_row)
        title_ls = FS_TITLE * 0.10
        self.proj_title = QLabel("")
        self.proj_title.setStyleSheet(
            f"color: {C_TITLE_BIG}; font-size: {FS_TITLE}px; font-weight: 500;"
            f" font-family: '{st.F_LABEL}'; letter-spacing: {title_ls}px;")

        # folder filter
        ff_wrap = QWidget()
        ff_wrap.setObjectName("folderFilterWrap")
        ff_wrap.setFixedSize(240, 32)
        ff_wrap.setStyleSheet(
            f"#folderFilterWrap {{ background: {C_PANEL}; border: 1px solid {C_BORDER}; border-radius: 8px; }}"
            f"#folderFilterWrap QLabel, #folderFilterWrap QLineEdit {{ background: transparent; border: none; }}")
        ffh = QHBoxLayout(ff_wrap)
        ffh.setContentsMargins(12, 8, 12, 8)
        ffh.setSpacing(8)
        ff_icon = QLabel("⌕")
        ff_icon.setStyleSheet(
            f"color: {C_TEXT}; font-size: {FS_LG}px; background: transparent;")
        self.folder_filter = QLineEdit()
        self.folder_filter.setPlaceholderText("Filter folder...")
        self.folder_filter.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: none; color: {C_TEXT}; font-size: {FS_MD}px; }}"
            f"QLineEdit::placeholder {{ color: {C_MUTED}; }}")
        self.folder_filter.textChanged.connect(self._folder_filter_debounce.start)
        self._wire_esc_clear(self.folder_filter)
        ff_ctrlf = QLabel("CTRL+F")
        ff_ctrlf.setStyleSheet(
            f"color: {C_MUTED}; font-size: {FS_XS}px; background: transparent; border: none;")
        ffh.addWidget(ff_icon)
        ffh.addWidget(self.folder_filter, 1)
        ffh.addWidget(ff_ctrlf)

        title_row.addWidget(self.proj_title)
        title_row.addStretch(1)
        title_row.addWidget(ff_wrap)
        ml.addWidget(self.title_row_w)

        body = QHBoxLayout()
        body.setContentsMargins(0, 4, 0, 0)
        body.setSpacing(0)

        # folder column
        folder_col = QWidget()
        self.folder_layout = QVBoxLayout(folder_col)
        self.folder_layout.setContentsMargins(0, 0, 0, 16)
        self.folder_layout.setSpacing(0)
        self.folder_label = SectionLabel("FOLDER", "panel")
        self.folder_layout.addWidget(self.folder_label)
        self.folder_scroll = QScrollArea()
        self.folder_scroll.setWidgetResizable(True)
        self.folder_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.folder_scroll.setStyleSheet("background: transparent;")
        self.folder_inner = QWidget()
        self.folder_inner_lay = QVBoxLayout(self.folder_inner)
        self.folder_inner_lay.setContentsMargins(0, 0, 0, 0)
        self.folder_inner_lay.setSpacing(0)
        self.folder_inner_lay.addStretch(1)

        def _folder_empty_click(e):
            if e.button() == Qt.MouseButton.LeftButton:
                self.current_shot_path = None
                self.current_task = None
                self._refresh_main_panel()
        self.folder_inner.mousePressEvent = _folder_empty_click

        self.folder_scroll.setWidget(self.folder_inner)
        self.folder_layout.addWidget(self.folder_scroll)

        # task column
        self.task_col = QWidget()
        task_col = self.task_col
        self.task_layout = QVBoxLayout(task_col)
        self.task_layout.setContentsMargins(0, 0, 0, 16)
        self.task_layout.setSpacing(0)
        self.task_label = SectionLabel("TASK", "panel")
        self.task_layout.addWidget(self.task_label)
        self.task_scroll = QScrollArea()
        self.task_scroll.setWidgetResizable(True)
        self.task_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.task_scroll.setStyleSheet("background: transparent;")
        self.task_inner = QWidget()
        self.task_inner_lay = QVBoxLayout(self.task_inner)
        self.task_inner_lay.setContentsMargins(0, 0, 0, 0)
        self.task_inner_lay.setSpacing(0)
        self.task_inner_lay.addStretch(1)
        self.task_scroll.setWidget(self.task_inner)
        self.task_layout.addWidget(self.task_scroll)
        self.task_inner.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.task_inner.customContextMenuRequested.connect(
            lambda pos: self._task_panel_menu(self.task_inner.mapToGlobal(pos)))

        body.addWidget(folder_col, 1)
        self.body_vsep = vsep()
        body.addWidget(self.body_vsep)
        body.addWidget(task_col, 1)
        ml.addLayout(body, 1)

        task_col.setMaximumWidth(0)
        self._task_anim = QPropertyAnimation(task_col, b"maximumWidth")
        self._task_anim.setDuration(220)
        self._task_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._task_visible = False

        root.addWidget(self.middle)

        # right sidebar: DCC
        self.right = QWidget()
        self.right.setMinimumWidth(220)
        rl = QVBoxLayout(self.right)
        rl.setContentsMargins(16, 20, 16, 16)
        rl.setSpacing(0)

        dcc_header_w = QWidget()
        dcc_header_w.setFixedHeight(32)
        dcc_header = QHBoxLayout(dcc_header_w)
        dcc_header.setContentsMargins(8, 8, 12, 8)
        dcc_header.setSpacing(0)
        dh = QLabel("DCC SOFTWARE")
        dh.setStyleSheet(
            f"color: {C_LABEL}; font-size: {FS_MD}px; font-weight: 500;"
            f" font-family: '{st.F_LABEL}'; background: transparent;")
        add = icon_button("add.svg", 16, C_LABEL)
        add.setIconSize(QSize(FS_MD, FS_MD))
        add.clicked.connect(self._add_dcc)
        dcc_header.addWidget(dh)
        dcc_header.addStretch(1)
        dcc_header.addWidget(add)
        rl.addWidget(dcc_header_w)

        self.dcc_layout = QVBoxLayout()
        self.dcc_layout.setSpacing(0)
        self.dcc_layout.setContentsMargins(0, 8, 0, 0)
        rl.addLayout(self.dcc_layout)
        rl.addStretch(1)

        root.addWidget(self.right)

        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 3)
        self.splitter.setStretchFactor(2, 1)
        self.splitter.setSizes([260, 780, 260])

        self._build_collections()
        self._build_dcc_panel()
        self._refresh_main_panel()

    # ---------- root folder ----------
    def _prompt_root(self):
        d = QFileDialog.getExistingDirectory(self, "Select Root Projects Folder",
                                             self.config.get("root_folder", ""))
        if d:
            self.config["root_folder"] = d
            save_json(CONFIG_PATH, self.config)
            self.refresh_projects()

    # ---------- project scanning ----------
    def refresh_projects(self):
        self.projects = []
        root = self.config.get("root_folder", "")
        if root and Path(root).is_dir():
            for p in sorted(Path(root).iterdir()):
                if p.is_dir():
                    meta = load_project_meta(p)
                    self.projects.append({
                        "name": meta.get("name", p.name),
                        "code": meta.get("code", p.name),
                        "folder": str(p),
                        "fps": meta.get("fps", 24),
                    })
        self._build_collections()
        self._refresh_project_list()

    # ---------- collections sidebar ----------
    def _clear_layout(self, lay):
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)

    def _build_collections(self):
        self._clear_layout(self.coll_section)
        self.coll_section.addWidget(SectionLabel("COLLECTION"))

        sel = self.config.get("selected_collection", "All Projects")
        all_count = len(self.projects)
        fav_count = len(self.config.get("favorites", []))
        arc_count = len(self.config.get("archived", []))

        for name, count, icon in [
            ("All Projects", all_count, "●"),
            ("Favorites", fav_count, "★"),
            ("Archived", arc_count, "⊟"),
        ]:
            self.coll_section.addWidget(
                self._make_coll_row(name, count, icon, sel == name))

        for cname, codes in self.config.get("collections", {}).items():
            self.coll_section.addWidget(self._make_coll_row(
                cname, len(codes), "", sel == cname))

    def _make_coll_row(self, name, count, icon, selected):
        r = Row()
        r.set_selected(selected)
        h = QHBoxLayout(r)
        h.setContentsMargins(20, 0, 12, 0)
        h.setSpacing(10)

        ic = QLabel(icon)
        ic.setFixedSize(12, 16)
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_color = C_ACCENT if (
            icon and selected and name == "All Projects") else C_TEXT
        ic.setStyleSheet(
            f"color: {icon_color}; font-size: {FS_MD}px; background: transparent;"
            f" font-family: '{st.F_BODY}';")
        h.addWidget(ic)

        lbl = QLabel(name)
        color = C_ACCENT if selected else C_TEXT
        weight = 500 if selected else 400
        lbl.setStyleSheet(
            f"color: {color}; font-size: {FS_MD}px; font-weight: {weight}; background: transparent;"
            f" font-family: '{st.F_BODY}';")
        h.addWidget(lbl)
        h.addStretch(1)

        cnt = QLabel(str(count))
        cnt.setStyleSheet(
            f"color: {C_ACCENT if selected else C_MUTED}; font-size: {FS_SM}px; background: transparent;"
            f" font-family: '{st.F_BODY}';")
        h.addWidget(cnt)

        def _press(e, n=name):
            if e.button() == Qt.MouseButton.LeftButton:
                self._select_collection(n)
        r.mousePressEvent = _press

        if name not in DEFAULT_COLLECTIONS:
            r.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            r.customContextMenuRequested.connect(
                lambda pos, n=name, w=r: self._collection_menu(pos, n, w))
        return r

    def _collection_menu(self, pos, name, widget):
        m = style_menu(QMenu(self))
        delete = m.addAction("Delete collection")
        a = m.exec(widget.mapToGlobal(pos))
        if a == delete:
            colls = self.config.setdefault("collections", {})
            if name in colls:
                del colls[name]
            if self.config.get("selected_collection") == name:
                self.config["selected_collection"] = "All Projects"
            save_json(CONFIG_PATH, self.config)
            self._build_collections()
            self._refresh_project_list()

    def _select_collection(self, name):
        self.config["selected_collection"] = name
        save_json(CONFIG_PATH, self.config)
        self._build_collections()
        self._refresh_project_list()

    def _wire_esc_clear(self, line_edit):
        original = line_edit.keyPressEvent

        def handler(e, le=line_edit, base=original):
            if e.key() == Qt.Key.Key_Escape:
                le.clear()
                le.clearFocus()
                return
            base(e)
        line_edit.keyPressEvent = handler

    # ---------- projects list ----------
    def _refresh_project_list(self):
        self._clear_layout(self.proj_section)

        header = QWidget()
        hh = QHBoxLayout(header)
        hh.setContentsMargins(8, 0, 12, 0)
        hh.setSpacing(0)
        header.setFixedHeight(32)
        lbl = QLabel("PROJECTS")
        lbl.setStyleSheet(
            f"color: {C_LABEL}; font-size: {FS_MD}px; font-weight: 500; background: transparent; font-family: '{st.F_LABEL}';")
        plus = icon_button("add.svg", 16, C_LABEL)
        plus.setIconSize(QSize(FS_MD, FS_MD))
        plus.clicked.connect(self._create_project)
        hh.addWidget(lbl)
        hh.addStretch(1)
        hh.addWidget(plus)
        self.proj_section.addWidget(header)

        sel_coll = self.config.get("selected_collection", "All Projects")
        favorites = set(self.config.get("favorites", []))
        archived = set(self.config.get("archived", []))
        user_colls = self.config.get("collections", {})

        if sel_coll == "All Projects":
            visible = [p for p in self.projects if p["code"] not in archived]
        elif sel_coll == "Favorites":
            visible = [p for p in self.projects if p["code"] in favorites]
        elif sel_coll == "Archived":
            visible = [p for p in self.projects if p["code"] in archived]
        else:
            codes = set(user_colls.get(sel_coll, []))
            visible = [p for p in self.projects if p["code"] in codes]

        q = self.search.text().strip().lower()
        if q:
            visible = [p for p in visible if q in p["name"].lower()
                       or q in p["code"].lower()]

        if not visible:
            empty = QLabel("no projects available")
            empty.setStyleSheet(
                f"color: {C_MUTED}; font-size: {FS_SM}px; background: transparent;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setFixedHeight(40)
            self.proj_section.addWidget(empty)
            return

        for p in visible:
            self.proj_section.addWidget(self._make_project_row(p))

    def _make_project_row(self, p):
        sel = self.current_project and self.current_project["folder"] == p["folder"]
        r = Row()
        r.set_selected(sel)
        r.setToolTip(p.get("name", p["code"]))
        h = QHBoxLayout(r)
        h.setContentsMargins(20, 0, 10, 0)
        h.setSpacing(10)
        lbl = QLabel(p["code"])
        lbl.setStyleSheet(
            f"color: {C_ACCENT if sel else C_TEXT}; font-size: {FS_MD}px;"
            f" font-weight: {500 if sel else 400}; background: transparent;")
        h.addWidget(lbl)
        h.addStretch(1)
        r.mousePressEvent = lambda e, proj=p: self._on_project_click(e, proj)
        r.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        r.customContextMenuRequested.connect(
            lambda pos, proj=p, w=r: self._project_menu(pos, proj, w))
        return r

    def _on_project_click(self, e, p):
        if e.button() == Qt.MouseButton.LeftButton:
            self.current_project = p
            self.current_shot_path = None
            self.current_task = None
            self._refresh_project_list()
            self._refresh_main_panel()

    def _project_menu(self, pos, p, widget):
        m = style_menu(QMenu(self))

        favorites = self.config.get("favorites", [])
        archived = self.config.get("archived", [])
        user_colls = self.config.get("collections", {})
        in_favs = p["code"] in favorites
        in_arc = p["code"] in archived
        member_colls = [c for c, codes in user_colls.items()
                        if p["code"] in codes]

        add_to = m.addMenu("add to collection")
        add_to.setStyleSheet(m.styleSheet())
        new_c = add_to.addAction("New Collection")
        add_to.addSeparator()
        fav_a = add_to.addAction("Unfavorite" if in_favs else "Favorites")
        arc_a = add_to.addAction("Unarchive" if in_arc else "Archived")
        user_actions = {}
        for cname in user_colls.keys():
            label = f"Remove from {cname}" if cname in member_colls else cname
            user_actions[cname] = add_to.addAction(label)
        open_f = m.addAction("open project folder")

        a = m.exec(widget.mapToGlobal(pos))
        if a is None:
            return
        if a == new_c:
            d = CreateCollectionDialog(self)
            if d.exec() == QDialog.DialogCode.Accepted:
                name = d.name()
                if name:
                    self.config.setdefault(
                        "collections", {}).setdefault(name, [])
                    if p["code"] not in self.config["collections"][name]:
                        self.config["collections"][name].append(p["code"])
                    save_json(CONFIG_PATH, self.config)
                    self._build_collections()
        elif a == fav_a:
            f = self.config.setdefault("favorites", [])
            if in_favs:
                f.remove(p["code"])
            elif p["code"] not in f:
                f.append(p["code"])
            save_json(CONFIG_PATH, self.config)
            self._build_collections()
            self._refresh_project_list()
        elif a == arc_a:
            ar = self.config.setdefault("archived", [])
            if in_arc:
                ar.remove(p["code"])
            elif p["code"] not in ar:
                ar.append(p["code"])
            save_json(CONFIG_PATH, self.config)
            self._build_collections()
            self._refresh_project_list()
        elif a == open_f:
            os.startfile(p["folder"])
        elif a in user_actions.values():
            for cname, act in user_actions.items():
                if act == a:
                    lst = self.config["collections"].setdefault(cname, [])
                    if cname in member_colls:
                        lst.remove(p["code"])
                    elif p["code"] not in lst:
                        lst.append(p["code"])
                    save_json(CONFIG_PATH, self.config)
                    self._build_collections()
                    self._refresh_project_list()

    # ---------- create project ----------
    def _create_project(self):
        if not self.config.get("root_folder"):
            QMessageBox.warning(self, "No root folder",
                                "Set a root projects folder first.")
            return
        d = CreateProjectDialog(self.config["root_folder"], self)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        v = d.values()
        if not v["name"] or not v["code"] or not v["folder"]:
            QMessageBox.warning(
                self, "Missing", "Name, code, and folder are required.")
            return
        if v["folder"].rstrip("\\/").lower() == self.config["root_folder"].rstrip("\\/").lower():
            proj_path = Path(v["folder"]) / v["code"]
        else:
            proj_path = Path(v["folder"])

        proj_path.mkdir(parents=True, exist_ok=True)
        for f in BASE_FOLDERS:
            (proj_path / f).mkdir(exist_ok=True)
        (proj_path / "library" / "scripts" /
         ".launcher").mkdir(parents=True, exist_ok=True)
        if v["advanced"]:
            for parent, subs in ADVANCED_FOLDERS.items():
                pdir = proj_path / parent
                pdir.mkdir(exist_ok=True)
                for s in subs:
                    (pdir / s).mkdir(exist_ok=True)

        save_project_meta(proj_path, {
            "name": v["name"], "code": v["code"], "fps": v["fps"],
            "advanced": v["advanced"],
        })
        self.refresh_projects()

    # ---------- main panel (folders + tasks) ----------
    def _refresh_main_panel(self):
        self._clear_layout_keep_stretch(self.folder_inner_lay)
        self._clear_layout_keep_stretch(self.task_inner_lay)

        if not self.current_project:
            self.proj_title.setText("")
            self.title_row_w.setVisible(False)
            self.folder_label.setVisible(False)
            self._animate_task_panel(False)
            return

        self.title_row_w.setVisible(True)
        self.folder_label.setVisible(True)
        self.proj_title.setText(self.current_project["name"])

        root = Path(self.current_project["folder"])
        self._add_folder_tree(root, depth=0)

        if self.current_shot_path:
            self._animate_task_panel(True)
            meta_tasks = self._load_shot_tasks(self.current_shot_path)
            type_by_name = {t.get("name"): t.get("type", "")
                            for t in meta_tasks}
            work_dir = Path(self.current_shot_path) / "work"
            folder_names = []
            if work_dir.is_dir():
                folder_names = sorted(
                    [p.name for p in work_dir.iterdir() if p.is_dir()])
            tasks = [(t["name"], t.get("type", ""))
                     for t in meta_tasks if t.get("name")]
            seen = {n for n, _ in tasks}
            for n in folder_names:
                if n not in seen:
                    tasks.append((n, type_by_name.get(n, "")))
            if tasks:
                for n, ttype in tasks:
                    self._add_task_row(n, ttype)
            else:
                empty = QLabel("no tasks available")
                empty.setStyleSheet(
                    f"color: {C_MUTED}; font-size: {FS_SM}px; background: transparent;")
                empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
                empty.setFixedHeight(40)
                self.task_inner_lay.insertWidget(
                    self.task_inner_lay.count() - 1, empty)
        else:
            self._animate_task_panel(False)

    def _animate_task_panel(self, show):
        if show == self._task_visible:
            return
        self._task_visible = show
        body_w = self.middle.width() if self.middle.width() else 800
        target = max(200, body_w // 2 - 20)
        try:
            self._task_anim.finished.disconnect()
        except TypeError:
            pass
        self._task_anim.stop()
        if show:
            self.task_label.setVisible(True)
            self.body_vsep.setVisible(True)
            self._task_anim.setStartValue(self.task_col.maximumWidth())
            self._task_anim.setEndValue(target)
            self._task_anim.finished.connect(
                lambda: self.task_col.setMaximumWidth(16777215))
        else:
            start = self.task_col.width() or self.task_col.maximumWidth()
            self.task_col.setMaximumWidth(start)
            self._task_anim.setStartValue(start)
            self._task_anim.setEndValue(0)

            def _on_closed():
                self.task_label.setVisible(False)
                self.body_vsep.setVisible(False)
            self._task_anim.finished.connect(_on_closed)
        self._task_anim.start()

    def _clear_layout_keep_stretch(self, lay):
        while lay.count() > 1:
            item = lay.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)

    def _add_folder_tree(self, path, depth, expanded_state=None):
        if expanded_state is None:
            expanded_state = getattr(self, "_folder_expanded", set())
            self._folder_expanded = expanded_state

        try:
            children = sorted([p for p in path.iterdir() if p.is_dir()])
        except Exception:
            children = []

        flt = self.folder_filter.text().strip().lower() if hasattr(
            self, "folder_filter") else ""

        for child in children:
            key = str(child)
            is_shot_leaf = self._is_leaf_role(self._node_role(child))

            if is_shot_leaf:
                has_children = False
            else:
                has_children = any(p.is_dir()
                                   for p in child.iterdir()) if child.is_dir() else False

            if flt:
                self_match = flt in child.name.lower()
                subtree_match = (
                    not is_shot_leaf and self._subtree_has_match(child, flt))
                if not (self_match or subtree_match):
                    continue
                is_open = subtree_match and not is_shot_leaf
            else:
                is_open = (key in expanded_state) and not is_shot_leaf

            row = self._make_folder_row(child, depth, is_open, has_children)
            self.folder_inner_lay.insertWidget(
                self.folder_inner_lay.count() - 1, row)

            if is_open:
                self._add_folder_tree(child, depth + 1, expanded_state)

    def _subtree_has_match(self, path, flt):
        try:
            for p in path.iterdir():
                if not p.is_dir():
                    continue
                if flt in p.name.lower():
                    return True
                if self._subtree_has_match(p, flt):
                    return True
        except Exception:
            pass
        return False

    def _shot_role(self, path):
        """Return 'shot_root' | 'sequence' | 'shot' | None based on position under <project>/shot."""
        if not self.current_project:
            return None
        proj_root = Path(self.current_project["folder"])
        try:
            rel = path.relative_to(proj_root)
        except ValueError:
            return None
        parts = rel.parts
        if not parts or parts[0] != "shot":
            return None
        if len(parts) == 1:
            return "shot_root"
        if len(parts) == 2:
            return "sequence"
        if len(parts) == 3:
            return "shot"
        return None

    def _asset_role(self, path):
        """Return 'asset_root' | 'asset_type' | 'asset' | None based on position under <project>/asset."""
        if not self.current_project:
            return None
        proj_root = Path(self.current_project["folder"])
        try:
            rel = path.relative_to(proj_root)
        except ValueError:
            return None
        parts = rel.parts
        if not parts or parts[0] != "asset":
            return None
        if len(parts) == 1:
            return "asset_root"
        if len(parts) == 2:
            return "asset_type"
        if len(parts) == 3:
            return "asset"
        return None

    def _node_role(self, path):
        """Unified role lookup for shot and asset trees."""
        return self._shot_role(path) or self._asset_role(path)

    def _is_leaf_role(self, role):
        return role in ("shot", "asset")

    def _make_folder_row(self, path, depth, is_open, has_children):
        role = self._node_role(path)
        is_shot = self._is_leaf_role(role)

        sel = self.current_shot_path == str(path)
        r = Row(variant="flat")
        r.set_selected(sel)
        h = QHBoxLayout(r)
        h.setContentsMargins(40, 0, 10, 0)
        h.setSpacing(10)

        for _ in range(depth):
            sp = QWidget()
            sp.setFixedSize(16, 16)
            h.addWidget(sp)

        if has_children:
            chev = chevron_label(is_open, 16, C_TEXT)
        else:
            chev = QWidget()
            chev.setFixedSize(16, 16)
        h.addWidget(chev)

        lbl = QLabel(path.name)
        lbl.setStyleSheet(
            f"color: {C_ACCENT if sel else C_TEXT}; font-size: {FS_MD}px;"
            f" font-weight: {500 if sel else 400}; background: transparent;")
        h.addWidget(lbl)
        h.addStretch(1)

        def click(e, p=path, shot=is_shot, has=has_children):
            if e.button() == Qt.MouseButton.LeftButton:
                if has:
                    key = str(p)
                    if key in self._folder_expanded:
                        self._folder_expanded.remove(key)
                    else:
                        self._folder_expanded.add(key)
                if shot:
                    self.current_shot_path = str(p)
                    self.current_task = None
                self._refresh_main_panel()
        r.mousePressEvent = click

        r.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        r.customContextMenuRequested.connect(
            lambda pos, p=path, role=role, w=r: self._shot_menu(pos, p, role, w))

        return r

    def _shot_metadata_path(self):
        return Path(self.current_project["folder"]) / "library" / "scripts" / ".launcher" / "shot_metadata.json"

    def _project_default_meta(self):
        proj = load_project_meta(self.current_project["folder"])
        return {"fps": proj.get("fps", 24)}

    def _save_shot_metadata(self, shot_name, values):
        path = self._shot_metadata_path()
        data = load_json(path, {})
        data[shot_name] = values
        save_json(path, data)

    def _task_metadata_path(self):
        return Path(self.current_project["folder"]) / "library" / "scripts" / ".launcher" / "task_metadata.json"

    def _load_task_types(self):
        data = load_json(TASK_DEFAULTS_PATH, {})
        return data.get("task_types", [])

    def _load_shot_tasks(self, shot_path):
        data = load_json(self._task_metadata_path(), {})
        return data.get(Path(shot_path).name, [])

    def _save_shot_tasks(self, shot_path, tasks):
        path = self._task_metadata_path()
        data = load_json(path, {})
        data[Path(shot_path).name] = tasks
        save_json(path, data)

    def _open_edit_tasks(self, shot_path):
        existing = self._load_shot_tasks(shot_path)
        d = EditTasksDialog(self, tasks=existing,
                            task_types=self._load_task_types())
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        new_tasks = d.values()
        self._save_shot_tasks(shot_path, new_tasks)
        work_dir = Path(shot_path) / "work"
        work_dir.mkdir(parents=True, exist_ok=True)
        for t in new_tasks:
            (work_dir / t["name"]).mkdir(exist_ok=True)
        self.current_shot_path = str(shot_path)
        self._refresh_main_panel()

    def _shot_menu(self, pos, path, role, widget):
        m = style_menu(QMenu(self))

        new_seq = new_shot = new_task = None
        new_asset_type = new_asset = None
        if role == "shot_root":
            new_seq = m.addAction("Add sequence")
        elif role == "sequence":
            new_shot = m.addAction("Create new shot")
        elif role == "shot":
            new_task = m.addAction("Edit tasks")
        elif role == "asset_root":
            new_asset_type = m.addAction("Add asset type")
        elif role == "asset_type":
            new_asset = m.addAction("Create new asset")
        elif role == "asset":
            new_task = m.addAction("Edit tasks")
        edit_props = m.addAction("Edit shot properties") if role == "shot" else None
        open_f = m.addAction("Open folder")

        a = m.exec(widget.mapToGlobal(pos))
        if a is None:
            return

        if a == new_seq:
            d = CreateSequenceDialog(self)
            if d.exec() != QDialog.DialogCode.Accepted:
                return
            n = d.name()
            if not n:
                QMessageBox.warning(
                    self, "Missing", "Sequence name is required.")
                return
            (path / n).mkdir(parents=True, exist_ok=True)
            self._folder_expanded.add(str(path))
            self._refresh_main_panel()
        elif a == new_shot:
            d = CreateShotDialog(self, defaults=self._project_default_meta())
            if d.exec() != QDialog.DialogCode.Accepted:
                return
            shot_name = d.shot()
            if not shot_name:
                QMessageBox.warning(self, "Missing", "Shot name is required.")
                return
            (path / shot_name).mkdir(parents=True, exist_ok=True)
            self._save_shot_metadata(shot_name, d.values())
            self._folder_expanded.add(str(path))
            self._refresh_main_panel()
        elif a == new_asset_type:
            d = CreateAssetTypeDialog(self)
            if d.exec() != QDialog.DialogCode.Accepted:
                return
            n = d.name()
            if not n:
                QMessageBox.warning(self, "Missing", "Asset type is required.")
                return
            (path / n).mkdir(parents=True, exist_ok=True)
            self._folder_expanded.add(str(path))
            self._refresh_main_panel()
        elif a == new_asset:
            d = CreateAssetDialog(self)
            if d.exec() != QDialog.DialogCode.Accepted:
                return
            n = d.name()
            if not n:
                QMessageBox.warning(self, "Missing", "Asset name is required.")
                return
            (path / n).mkdir(parents=True, exist_ok=True)
            self._folder_expanded.add(str(path))
            self._refresh_main_panel()
        elif a == new_task:
            self._open_edit_tasks(path)
        elif a == edit_props:
            self._edit_shot_properties(path)
        elif a == open_f:
            os.startfile(path)

    def _edit_shot_properties(self, path):
        shot_name = path.name
        existing = load_json(self._shot_metadata_path(), {}).get(shot_name, {})
        defaults = {**self._project_default_meta(), **existing}
        d = CreateShotDialog(self, defaults=defaults, shot_name=shot_name)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        self._save_shot_metadata(shot_name, d.values())
        self._refresh_main_panel()

    def _add_task_row(self, name, ttype=""):
        sel = self.current_task == name
        r = Row(variant="flat")
        r.set_selected(sel)
        h = QHBoxLayout(r)
        h.setContentsMargins(40, 0, 10, 0)
        h.setSpacing(6)

        name_color = C_ACCENT if sel else C_TEXT
        weight = 500 if sel else 400
        name_lbl = QLabel(name)
        name_lbl.setContentsMargins(0, 0, 0, 0)
        name_lbl.setStyleSheet(
            f"color: {name_color}; font-size: {FS_MD}px; font-weight: {weight}; background: transparent;")
        h.addWidget(name_lbl)

        if ttype:
            type_lbl = QLabel(f"({ttype})")
            type_lbl.setContentsMargins(0, 0, 0, 0)
            type_lbl.setStyleSheet(
                f"color: {C_MUTED}; font-size: {FS_MD}px; font-weight: 400; background: transparent;")
            h.addWidget(type_lbl)

        h.addStretch(1)

        def _press(e, n=name):
            if e.button() == Qt.MouseButton.LeftButton:
                self._on_task_click(n)
        r.mousePressEvent = _press
        r.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        r.customContextMenuRequested.connect(
            lambda pos, n=name, w=r: self._task_menu(pos, n, w))
        self.task_inner_lay.insertWidget(self.task_inner_lay.count() - 1, r)

    def _task_panel_menu(self, global_pos):
        if not self.current_shot_path:
            return
        m = style_menu(QMenu(self))
        edit_t = m.addAction("Edit tasks")
        a = m.exec(global_pos)
        if a == edit_t:
            self._open_edit_tasks(Path(self.current_shot_path))

    def _task_menu(self, pos, task_name, widget):
        if not self.current_shot_path:
            return
        m = style_menu(QMenu(self))
        open_f = m.addAction("Open folder")
        edit_t = m.addAction("Edit tasks")
        a = m.exec(widget.mapToGlobal(pos))
        if a == open_f:
            task_dir = Path(self.current_shot_path) / "work" / task_name
            task_dir.mkdir(parents=True, exist_ok=True)
            os.startfile(task_dir)
        elif a == edit_t:
            self._open_edit_tasks(Path(self.current_shot_path))

    def _on_task_click(self, name):
        self.current_task = name
        self._refresh_main_panel()

    # ---------- DCC panel ----------
    def _build_dcc_panel(self):
        self._clear_layout(self.dcc_layout)
        for app in self.apps:
            row = DCCRow(app, self._launch_dcc,
                         self._edit_dcc, self._delete_dcc, self)
            row.setParent(self.right)
            self.dcc_layout.addWidget(row)
            if app["name"] in self.expanded_dccs:
                for v in app.get("versions", []):
                    self.dcc_layout.addWidget(self._make_version_row(app, v))

    def toggle_dcc_expanded(self, name, expanded):
        if expanded:
            self.expanded_dccs.add(name)
        else:
            self.expanded_dccs.discard(name)
        self._build_dcc_panel()

    def _make_version_row(self, app, v):
        r = Row()
        h = QHBoxLayout(r)
        h.setContentsMargins(20, 0, 12, 0)
        h.setSpacing(12)
        spacer = QWidget()
        spacer.setFixedWidth(32)
        spacer.setStyleSheet("background: transparent;")
        h.addWidget(spacer)
        valid = bool(v.get("path") and Path(v["path"]).exists())
        text = f"{app['name']} {v.get('version', '')}".strip()
        lbl = QLabel(text)
        color = C_TEXT if valid else "#4a4a4d"
        lbl.setStyleSheet(
            f"color: {color}; font-size: {FS_MD}px; font-weight: 300; background: transparent;")
        h.addWidget(lbl)
        h.addStretch(1)

        def _press(e, a=app, ver=v, ok=valid):
            if e.button() == Qt.MouseButton.LeftButton and ok:
                self._launch_dcc(a, ver)
        r.mousePressEvent = _press

        r.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        r.customContextMenuRequested.connect(
            lambda pos, a=app, ver=v, w=r: self._version_menu(pos, a, ver, w))
        return r

    def _version_menu(self, pos, app, version, widget):
        m = style_menu(QMenu(self))
        open_a = m.addAction("Open in explorer")
        edit_a = m.addAction("Edit version")
        a = m.exec(widget.mapToGlobal(pos))
        if a is None:
            return
        if a == open_a:
            path = version.get("path", "")
            folder = Path(path).parent if path else None
            if folder and folder.exists():
                os.startfile(folder)
            else:
                QMessageBox.warning(
                    self, "Not found",
                    f"Folder does not exist:\n{folder}")
        elif a == edit_a:
            self._edit_dcc(app)

    def _add_dcc(self):
        d = DCCEditDialog(parent=self)
        if d.exec() == QDialog.DialogCode.Accepted:
            v = d.values()
            if v["name"]:
                self.apps.append(v)
                save_apps(self.apps)
                self._build_dcc_panel()

    def _edit_dcc(self, app):
        d = DCCEditDialog(app=app, parent=self)
        if d.exec() == QDialog.DialogCode.Accepted:
            v = d.values()
            for i, a in enumerate(self.apps):
                if a["name"] == app["name"]:
                    self.apps[i] = v
                    break
            save_apps(self.apps)
            self._build_dcc_panel()

    def _delete_dcc(self, app):
        if QMessageBox.question(self, "Delete", f"Delete {app['name']}?") == QMessageBox.StandardButton.Yes:
            self.apps = [a for a in self.apps if a["name"] != app["name"]]
            save_apps(self.apps)
            self._build_dcc_panel()

    # ---------- launch ----------
    def _launch_dcc(self, app, version):
        if not self.current_task or not self.current_shot_path:
            QMessageBox.information(
                self, "Select task", "Select a shot and task first.")
            return
        exe = version.get("path", "")
        if not exe or not Path(exe).exists():
            QMessageBox.warning(self, "Missing exe",
                                f"Executable not found: {exe}")
            return

        dcc_dir_name = app["name"].lower().replace(" ", "")
        task_dir = Path(self.current_shot_path) / "work" / \
            self.current_task / dcc_dir_name
        task_dir.mkdir(parents=True, exist_ok=True)

        ext_map = {"houdini": ".hip", "blender": ".blend", "maya": ".ma",
                   "nuke": ".nk", "photoshop": ".psd", "aftereffects": ".aep",
                   "premierepro": ".prproj", "illustrator": ".ai"}
        ext = ext_map.get(dcc_dir_name)

        existing = []
        if ext:
            existing = sorted(task_dir.glob(f"*{ext}"))

        proj_meta = load_project_meta(self.current_project["folder"])
        shot_name = Path(self.current_shot_path).name
        shot_meta = load_json(self._shot_metadata_path(), {}).get(shot_name, {})
        fps = int(shot_meta.get("fps", proj_meta.get("fps", 24)))
        frame_start = int(shot_meta.get("frame_start", 1001))
        frame_end = int(shot_meta.get("frame_end", 1001))

        if app["name"].lower() == "houdini":
            banner = (
                "    _    __  __ __  __ _     \n"
                "   / \\  |  \\/  |  \\/  | |    \n"
                "  / _ \\ | |\\/| | |\\/| | |    \n"
                " / ___ \\| |  | | |  | | |___ \n"
                "/_/   \\_\\_|  |_|_|  |_|_____|\n"
            )
            # Opsi C: if no workfile exists yet, set the intended next-version
            # filename via setName() so Ctrl+S writes to the right place
            # without creating an empty file on disk.
            if not existing:
                intended = task_dir / f"{shot_name}_{self.current_task}_v001.hip"
                set_name_line = (
                    f'hou.hipFile.setName(r"{intended.as_posix()}")\n'
                    f"print('[AMM Launcher] intended save path: {intended.name}')\n"
                )
            else:
                set_name_line = ""

            shot_dir = Path(self.current_shot_path).as_posix()
            export_dir = f"{shot_dir}/publish"
            render_dir = f"{shot_dir}/publish/render"

            script = (
                "import os, hou\n"
                f"print(r'''{banner}''')\n"
                "print('[AMM Launcher] applying shot settings')\n"
                f"print('  shot:        {shot_name}')\n"
                f"print('  task:        {self.current_task}')\n"
                f"print('  fps:         {fps}')\n"
                f"print('  frame range: {frame_start} - {frame_end}')\n"
                "print('=' * 50)\n"
                f"hou.setFps({fps})\n"
                f"hou.playbar.setFrameRange({frame_start}, {frame_end})\n"
                f"hou.playbar.setPlaybackRange({frame_start}, {frame_end})\n"
                f"hou.setFrame({frame_start})\n"
                f"{set_name_line}"
                "print('[AMM Launcher] setting global variables')\n"
                f'hou.hscript("set -g SHOT = {shot_name}")\n'
                f'hou.hscript("set -g SHOTSTART = {frame_start}")\n'
                f'hou.hscript("set -g SHOTEND = {frame_end}")\n'
                'hou.hscript("set -g CACHE = $HIP/sim")\n'
                'hou.hscript("set -g FLIP = $HIP/render")\n'
                f'hou.hscript("set -g EXPORT = {export_dir}")\n'
                f'hou.hscript("set -g RENDER = {render_dir}")\n'
                'hou.hscript("varchange")\n'
                f"print('  $SHOT      = {shot_name}')\n"
                f"print('  $SHOTSTART = {frame_start}')\n"
                f"print('  $SHOTEND   = {frame_end}')\n"
                "print('  $CACHE     = $HIP/sim')\n"
                "print('  $FLIP      = $HIP/render')\n"
                f"print('  $EXPORT    = {export_dir}')\n"
                f"print('  $RENDER    = {render_dir}')\n"
                "print('[AMM Launcher] done')\n"
                "try: os.remove(__file__)\n"
                "except Exception: pass\n"
            )
            fd, py_path = tempfile.mkstemp(suffix="_amml_init.py", text=True)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(script)
            args = [exe]
            if existing:
                args.append(str(existing[-1]))
            args.append(py_path)

            env = os.environ.copy()
            plugin_path = str(HOUDINI_PLUGIN_DIR)
            existing_hpath = env.get("HOUDINI_PATH", "")
            env["HOUDINI_PATH"] = (
                f"{plugin_path};{existing_hpath}" if existing_hpath
                else f"{plugin_path};&"
            )
            env["AMM_TASK_DIR"] = str(task_dir)
            env["AMM_SHOT"] = shot_name
            env["AMM_TASK"] = self.current_task
            env["AMM_PROJECT_DIR"] = str(self.current_project["folder"])
            subprocess.Popen(args, env=env)
        elif app["name"].lower() == "blender":
            intended = (
                str(existing[-1]) if existing
                else str(task_dir / f"{shot_name}_{self.current_task}_v001.blend")
            )
            blender_init = (
                "import sys, bpy\n"
                f"sys.path.insert(0, r'{BLENDER_PLUGIN_DIR.as_posix()}')\n"
                "import amm_blender\n"
                "amm_blender.register()\n"
                "print('=' * 50)\n"
                "print('[AMM Launcher] Blender plugin loaded')\n"
                f"print('  shot:     {shot_name}')\n"
                f"print('  task:     {self.current_task}')\n"
                f"print('  intended: {intended}')\n"
                "print('=' * 50)\n"
            )
            fd, py_path = tempfile.mkstemp(suffix="_amml_blender_init.py",
                                           text=True)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(blender_init)

            args = [exe]
            if existing:
                args += ["--open-last", str(existing[-1])]
                # actually use direct file arg
                args = [exe, str(existing[-1]), "--python", py_path]
            else:
                args = [exe, "--python", py_path]

            env = os.environ.copy()
            env["AMM_TASK_DIR"] = str(task_dir)
            env["AMM_SHOT"] = shot_name
            env["AMM_TASK"] = self.current_task
            env["AMM_PROJECT_DIR"] = str(self.current_project["folder"])
            env["AMM_INTENDED"] = intended
            subprocess.Popen(args, env=env)
        elif existing:
            subprocess.Popen([exe, str(existing[-1])])
        else:
            subprocess.Popen([exe])


def main():
    app = QApplication(sys.argv)
    body, label = ensure_fonts()
    apply_resolved_fonts(body, label)
    w = Launcher()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
