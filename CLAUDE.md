# AMM Launcher

PyQt6 desktop launcher for a VFX/animation pipeline. Browse projects → pick a shot → pick a task → launch a DCC (Houdini, Blender, Maya, Nuke, etc.) into the right working directory.

## Run it

```
python AMML_v001.py
```

Requires PyQt6. Single entry point — `AMML_v001.py` just calls `amml.main.main()`.

## Layout

```
AMML_v001.py            # entry point (9 lines)
amml_config.json        # user config: root folder, collections, favorites, archived
apps.json               # DCC app definitions (name, icon, versions+exe paths)
task_defaults.json      # list of task type names shown in EditTasksDialog dropdown
icons/                  # SVG icons used by the UI
amml/
  styles.py             # colors (C_*), font families (F_*), font sizes (FS_*)
  config.py             # APP_DIR + JSON load/save helpers + folder constants
  widgets.py            # Row, Toggle, SectionLabel, icon_button, chevron_label, style_menu, separators
  main.py               # Launcher (QMainWindow) — sidebar + folder/task panel + DCC panel
  dialogs/
    base.py             # BaseFormDialog + make_field_row + make_button_row + make_title_row
    create_project.py
    create_sequence.py
    create_shot.py
    edit_tasks.py
    dcc_edit.py
  panels/
    dcc_row.py          # DCCRow (right-sidebar app entry with version dropdown)
```

## Architecture notes

- **Self-contained.** `APP_DIR` is `Path(__file__).resolve().parent.parent` — JSON files and icons sit next to `AMML_v001.py`. The folder can be moved anywhere without breaking imports or paths.
- **All imports are relative** (`from . import styles as st`, `from ..widgets import Row`).
- **Fonts are runtime-resolved.** `ensure_fonts()` picks `Inter`/`Space Grotesk` if installed, else falls back. `apply_resolved_fonts()` writes the resolved names back to `styles.F_BODY`/`styles.F_LABEL`. **Always reference fonts as `st.F_BODY` / `st.F_LABEL` inside f-strings** — never `from .styles import F_BODY` at module top, because that snapshots the value before resolution.
- **Project structure on disk:**
  - `<root>/<project>/library/scripts/.launcher/` holds `project_metadata.json`, `shot_metadata.json`, `task_metadata.json`.
  - `<project>/shot/<sequence>/<shotname>/work/<task>/<dcc>/` is where DCC files land.
  - `_shot_role()` in `main.py` distinguishes shot_root / sequence / shot purely by depth under `<project>/shot`.
- **Dialog pattern.** All five dialogs subclass `BaseFormDialog`. Override `TITLE`, optionally `ROWS_MARGINS`, build fields in `__init__` via `self._add_field_row(label, widget)`, call `self._finish()` at the end to append the Save/Cancel buttons.

## Conventions

- Use the styled `style_menu(QMenu(self))` for popup menus, not raw `QMenu`.
- Use `Row(variant="sidebar")` for the left sidebar (rounded, bordered when selected) or `Row(variant="flat")` for full-width fills.
- Keyboard: `Ctrl+Shift+F` focuses project search, `Ctrl+F` focuses folder filter, `Esc` clears either.
- DCC launching: `_launch_dcc()` requires both a shot and a task selected; it opens the most recent file in `<task>/<dcc>/` if one exists, else launches a fresh instance. Houdini gets a one-time `_amml_init.py` that sets fps.

## Known issues / deferred work

The original review flagged several things that are **not yet addressed** in this version:

- Full UI rebuild on every interaction (`_build_collections`, `_refresh_project_list`, `_refresh_main_panel` clear and rebuild). Search/filter typing fires the rebuild on every keystroke — debouncing would help with large project counts.
- `Path.exists()` called inside paint paths (`DCCRow.__init__`, `mousePressEvent`, `_make_version_row`).
- `load_json` silently swallows exceptions and returns the default — corrupted configs get overwritten without warning.
- `os.startfile` is Windows-only.
- `ext_map` and Houdini-only startup script in `_launch_dcc` are hard-coded; should move to a config file (`dcc_handlers.json`).
- `r.mousePressEvent = lambda ...` reassignment pattern is used everywhere instead of subclassing or signals.
- No type hints, no tests, no `requirements.txt`/`pyproject.toml`.

## Working in this codebase

- Prefer editing existing modules over creating new ones.
- New dialogs should subclass `BaseFormDialog`. Don't reimplement the Save/Cancel block — call `make_button_row()` or use `_finish()`.
- New popup menus should use `style_menu()`.
- The previous monolithic version lives at the parent folder's `AMML_v001.py` (and `old/AMML_v002.py`, `AMML_v003.py`) for reference — do not edit those; they're kept as historical snapshots.
