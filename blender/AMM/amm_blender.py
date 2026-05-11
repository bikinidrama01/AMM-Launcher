"""AMM plugin for Blender — minimal version (native UI).

Loaded by AMM Launcher via `--python <init.py>` which:
  1) appends this folder to sys.path
  2) imports this module
  3) calls register()

Reads env vars set by launcher:
  AMM_TASK_DIR  - folder where .blend files live
  AMM_SHOT      - shot name
  AMM_TASK      - task name
  AMM_INTENDED  - intended first-save filepath (full path)
"""
import os
import re
from pathlib import Path

import bpy

VERSION_RE = re.compile(r"_v(\d+)\.blend$", re.IGNORECASE)


# ---------------- helpers ----------------

def _task_dir():
    d = os.environ.get("AMM_TASK_DIR")
    return Path(d) if d else None


def _default_base():
    shot = os.environ.get("AMM_SHOT", "shot")
    task = os.environ.get("AMM_TASK", "task")
    return f"{shot}_{task}"


def _next_version_path(base_name):
    d = _task_dir()
    if d is None:
        return None
    d.mkdir(parents=True, exist_ok=True)
    versions = []
    for p in d.glob(f"{base_name}_v*.blend"):
        m = VERSION_RE.search(p.name)
        if m:
            versions.append(int(m.group(1)))
    next_v = (max(versions) + 1) if versions else 1
    return d / f"{base_name}_v{next_v:03d}.blend"


def _current_base():
    """Strip _v###.blend from current filename; fallback to env-derived default."""
    fp = bpy.data.filepath
    if fp:
        name = os.path.basename(fp)
        m = VERSION_RE.search(name)
        if m:
            return name[:m.start()]
    return _default_base()


def _list_workfiles():
    """Return list of (version_int, Path), sorted newest first."""
    d = _task_dir()
    if d is None or not d.exists():
        return []
    files = []
    for p in d.glob("*.blend"):
        m = VERSION_RE.search(p.name)
        v = int(m.group(1)) if m else -1
        files.append((v, p))
    files.sort(key=lambda x: (-x[0], x[1].name.lower()))
    return files


def _report(self, level, msg):
    """Helper for operators — show in info area + console."""
    self.report({level}, msg)
    print(f"[AMM] {msg}")


# ---------------- operators ----------------

class AMM_OT_save_increment(bpy.types.Operator):
    """Save the current scene as the next _v### in the task folder"""
    bl_idname = "amm.save_increment"
    bl_label = "Save Increment"

    def execute(self, context):
        d = _task_dir()
        if d is None:
            _report(self, 'ERROR',
                    "AMM_TASK_DIR not set. Launch Blender via AMM Launcher.")
            return {'CANCELLED'}

        base = _current_base()
        target = _next_version_path(base)
        if target is None:
            _report(self, 'ERROR', "Could not compute target path.")
            return {'CANCELLED'}

        bpy.ops.wm.save_as_mainfile(filepath=str(target))
        _report(self, 'INFO', f"saved {target.name}")
        return {'FINISHED'}


class AMM_OT_work_files(bpy.types.Operator):
    """List workfiles in this task folder (native enum dropdown)"""
    bl_idname = "amm.work_files"
    bl_label = "Work Files"

    def _items(self, context):
        items = []
        for _v, p in _list_workfiles():
            try:
                size_mb = p.stat().st_size / (1024.0 * 1024.0)
                desc = f"{size_mb:.1f} MB"
            except OSError:
                desc = ""
            items.append((str(p), p.name, desc))
        if not items:
            items = [("__empty__", "(no .blend files yet)", "")]
        return items

    file: bpy.props.EnumProperty(
        name="Workfile",
        description="Pick a version to open",
        items=_items,
    )

    def execute(self, context):
        if self.file == "__empty__":
            return {'CANCELLED'}
        if self.file == bpy.data.filepath:
            _report(self, 'INFO', "already open")
            return {'CANCELLED'}
        bpy.ops.wm.open_mainfile(filepath=self.file)
        _report(self, 'INFO', f"opened {os.path.basename(self.file)}")
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420)


class AMM_OT_show_intended(bpy.types.Operator):
    """Print the intended first-save path to the console"""
    bl_idname = "amm.show_intended"
    bl_label = "Show Intended Save Path"

    def execute(self, context):
        intended = os.environ.get("AMM_INTENDED", "(not set)")
        current = bpy.data.filepath or "(unsaved)"
        msg = f"intended first-save: {intended}    current: {current}"
        _report(self, 'INFO', msg)
        return {'FINISHED'}


# ---------------- menu ----------------

class AMM_MT_main(bpy.types.Menu):
    bl_idname = "AMM_MT_main"
    bl_label = "AMM"

    def draw(self, context):
        layout = self.layout
        layout.operator(AMM_OT_work_files.bl_idname, text="Work Files...")
        layout.operator(AMM_OT_save_increment.bl_idname, text="Save Increment")
        layout.separator()
        layout.operator(AMM_OT_show_intended.bl_idname,
                        text="Show Intended Save Path")


def _draw_topbar(self, context):
    """Inject AMM menu into the topbar editor menus."""
    self.layout.menu(AMM_MT_main.bl_idname)


# ---------------- register ----------------

_classes = (
    AMM_OT_save_increment,
    AMM_OT_work_files,
    AMM_OT_show_intended,
    AMM_MT_main,
)


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    bpy.types.TOPBAR_MT_editor_menus.append(_draw_topbar)
    print("[AMM] menu registered")


def unregister():
    bpy.types.TOPBAR_MT_editor_menus.remove(_draw_topbar)
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
