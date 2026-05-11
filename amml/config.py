"""Paths, JSON helpers, project + task constants."""
import json
from pathlib import Path

# package layout: new/amml/config.py — app data lives next to AMML_v001.py
APP_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = APP_DIR / "amml_config.json"
APPS_JSON_PATH = APP_DIR / "apps.json"
ICONS_DIR = APP_DIR / "icons"
TASK_DEFAULTS_PATH = APP_DIR / "task_defaults.json"
HOUDINI_PLUGIN_DIR = APP_DIR / "houdini" / "AMM"
BLENDER_PLUGIN_DIR = APP_DIR / "blender" / "AMM"

DEFAULT_TASKS = ["concept", "modeling", "layout", "fx", "rigging",
                 "animation", "lighting", "compositing", "editing"]

DEFAULT_COLLECTIONS = ["All Projects", "Favorites", "Archived"]

BASE_FOLDERS = ["library", "editorial", "io", "shot", "asset"]
ADVANCED_FOLDERS = {
    "library": ["gizmo", "material", "moodboard", "references", "scripts", "template", "texture"],
    "editorial": ["publish", "work"],
    "io": ["incoming", "outgoing"],
    "shot": [],
    "asset": [],
    "rnd": [],
}


def load_json(path, default):
    try:
        if Path(path).exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_config():
    return load_json(CONFIG_PATH, {
        "root_folder": "",
        "collections": {},
        "favorites": [],
        "archived": [],
        "selected_collection": "All Projects",
    })


def load_apps():
    data = load_json(APPS_JSON_PATH, {"apps": []})
    return data.get("apps", [])


def save_apps(apps):
    save_json(APPS_JSON_PATH, {"apps": apps})


def project_meta_path(project_dir):
    return Path(project_dir) / "library" / "scripts" / ".launcher" / "project_metadata.json"


def load_project_meta(project_dir):
    return load_json(project_meta_path(project_dir), {})


def save_project_meta(project_dir, meta):
    save_json(project_meta_path(project_dir), meta)
