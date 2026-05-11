"""AMM workfile tools - driven by env vars set by AMM Launcher.

Required env vars (set by amml/main.py:_launch_dcc):
  AMM_TASK_DIR     - absolute folder where .hip files live
  AMM_SHOT         - shot name, e.g. 'sh010'
  AMM_TASK         - task name, e.g. 'animation'
  AMM_PROJECT_DIR  - project root (used to find shot_metadata.json)
"""
import json
import os
import re
from pathlib import Path

import hou

VERSION_RE = re.compile(r"_v(\d+)\.hip$", re.IGNORECASE)


def _env(key):
    val = os.environ.get(key)
    if not val:
        hou.ui.displayMessage(
            f"AMM env var '{key}' not set.\n"
            "Launch Houdini via AMM Launcher to use these tools.",
            severity=hou.severityType.Error,
            title="AMM",
        )
        return None
    return val


def _task_dir():
    d = _env("AMM_TASK_DIR")
    return Path(d) if d else None


def _default_base():
    shot = os.environ.get("AMM_SHOT", "shot")
    task = os.environ.get("AMM_TASK", "task")
    return f"{shot}_{task}"


def _next_version_path(base_name):
    """Return Path of next available <base_name>_v###.hip in task dir."""
    d = _task_dir()
    if d is None:
        return None
    d.mkdir(parents=True, exist_ok=True)
    versions = []
    for p in d.glob(f"{base_name}_v*.hip"):
        m = VERSION_RE.search(p.name)
        if m:
            versions.append(int(m.group(1)))
    next_v = (max(versions) + 1) if versions else 1
    return d / f"{base_name}_v{next_v:03d}.hip"


def _current_base():
    """Strip _v###.hip from current hip name; fallback to env-derived default."""
    name = hou.hipFile.basename()
    m = VERSION_RE.search(name)
    if m:
        return name[:m.start()]
    return _default_base()


def save_increment():
    """Save the current scene as the next _v### in the task folder.

    Public so it can be triggered directly from a menu item / hotkey.
    """
    base = _current_base()
    target = _next_version_path(base)
    if target is None:
        return
    hou.hipFile.save(str(target))
    hou.ui.setStatusMessage(
        f"[AMM] saved {target.name}",
        hou.severityType.ImportantMessage,
    )


# Internal alias kept for back-compat with work_files() below.
_save_increment = save_increment


def _read_shot_meta():
    """Return dict of shot metadata (fps, frame_start, frame_end, ...) or {}."""
    proj = os.environ.get("AMM_PROJECT_DIR")
    shot = os.environ.get("AMM_SHOT")
    if not proj or not shot:
        return {}
    meta_path = (Path(proj) / "library" / "scripts" / ".launcher"
                 / "shot_metadata.json")
    if not meta_path.exists():
        return {}
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}
    # Project-level fps fallback
    proj_meta_path = (Path(proj) / "library" / "scripts" / ".launcher"
                      / "project_metadata.json")
    proj_meta = {}
    if proj_meta_path.exists():
        try:
            with open(proj_meta_path, "r", encoding="utf-8") as f:
                proj_meta = json.load(f)
        except (OSError, json.JSONDecodeError):
            proj_meta = {}
    shot_meta = dict(data.get(shot, {}))
    # Fill fps from project if missing
    shot_meta.setdefault("fps", proj_meta.get("fps", 24))
    shot_meta.setdefault("frame_start", 1001)
    shot_meta.setdefault("frame_end", 1001)
    return shot_meta


def reload_settings():
    """Re-read shot metadata from disk and apply to current Houdini scene.

    Useful when fps / frame range changed in AMM Launcher mid-session and
    you don't want to relaunch Houdini.
    """
    meta = _read_shot_meta()
    if not meta:
        hou.ui.displayMessage(
            "Couldn't read shot metadata. Launch via AMM Launcher with "
            "an existing shot.",
            severity=hou.severityType.Warning, title="AMM",
        )
        return

    fps = int(meta["fps"])
    fs = int(meta["frame_start"])
    fe = int(meta["frame_end"])

    hou.setFps(fps)
    hou.playbar.setFrameRange(fs, fe)
    hou.playbar.setPlaybackRange(fs, fe)
    # don't move current frame if already inside the new range
    cf = hou.frame()
    if cf < fs or cf > fe:
        hou.setFrame(fs)

    hou.ui.setStatusMessage(
        f"[AMM] reloaded shot settings -> fps {fps}, range {fs}-{fe}",
        hou.severityType.ImportantMessage,
    )
    print(f"[AMM] reload_settings: fps={fps} frame_range={fs}-{fe}")


def _list_workfiles():
    d = _task_dir()
    if d is None or not d.exists():
        return []
    files = []
    for p in d.glob("*.hip"):
        m = VERSION_RE.search(p.name)
        v = int(m.group(1)) if m else -1
        files.append((v, p))
    # newest version first; non-versioned files at bottom
    files.sort(key=lambda x: (-x[0], x[1].name.lower()))
    return files


def work_files():
    """Open the WORKFILE dialog. Save Increment saves next version."""
    d = _task_dir()
    if d is None:
        return

    # Force a fresh import so edits to amm_ui take effect without restarting Houdini.
    import sys
    sys.modules.pop("amm_ui", None)
    import amm_ui

    files = _list_workfiles()
    dlg = amm_ui.WorkFilesDialog(files)
    exec_fn = getattr(dlg, "exec", None) or dlg.exec_
    result = exec_fn()

    if result == amm_ui.SAVE_INCREMENT:
        _save_increment()
    elif result == amm_ui.OPEN_FILE:
        target = dlg.chosen_path
        if not target:
            return
        if target == hou.hipFile.path():
            return  # already open
        try:
            hou.hipFile.load(target)
        except hou.LoadWarning as w:
            hou.ui.displayMessage(str(w), severity=hou.severityType.Warning,
                                  title="AMM - Load Warning")
        hou.ui.setStatusMessage(
            f"[AMM] opened {Path(target).name}",
            hou.severityType.ImportantMessage,
        )
