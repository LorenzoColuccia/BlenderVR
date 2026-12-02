import datetime
import json
import os

import bpy

from ..core.version import VERSION

ROOT = __package__.rsplit(".", 1)[0]
ENV = "VRMODELER_RECORDINGS"


def recordings_dir():
    path = os.environ.get(ENV, "")
    if not path:
        try:
            path = bpy.utils.extension_path_user(ROOT, path="recordings", create=True)
        except ValueError:
            path = os.path.join(bpy.utils.user_resource("CONFIG"), "vrmodeler", "recordings")
    os.makedirs(path, exist_ok=True)
    return path


def user_file(name):
    try:
        folder = bpy.utils.extension_path_user(ROOT, create=True)
    except ValueError:
        folder = os.path.join(bpy.utils.user_resource("CONFIG"), "vrmodeler")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, name)


def load_json(name):
    try:
        with open(user_file(name), encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_json(name, data):
    path = user_file(name)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)
    os.replace(temp, path)


def new_recording_path(kind):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    return os.path.join(recordings_dir(), f"{stamp}-{kind}.jsonl.gz")


def header(kind, scene):
    return {
        "source": kind,
        "addon": VERSION,
        "blender": bpy.app.version_string,
        "file": bpy.data.filepath,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "settings": settings(),
        "scene": scene.snapshot(),
    }


def preferences():
    addon = bpy.context.preferences.addons.get(ROOT)
    return None if addon is None else addon.preferences


def settings():
    prefs = preferences()
    if prefs is None:
        return {}
    return {"grab_boost": prefs.grab_boost, "fly_speed": prefs.fly_speed,
            "scale_world": prefs.scale_world}


def record_enabled():
    prefs = preferences()
    return True if prefs is None else prefs.record_sessions
