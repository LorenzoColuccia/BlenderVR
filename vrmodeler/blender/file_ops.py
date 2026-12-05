import os

import bpy

from ..core import files, savenames
from . import steps

FAILED = "Could not save"
NOTHING = "Nothing to export: select an object"


def short_name(path):
    return os.path.basename(path)


def where(verb, path):
    return f"{verb} {short_name(path)} in {files.short(os.path.dirname(path))}"


def current_path():
    return bpy.data.filepath


def state():
    path = current_path()
    return {"name": short_name(path) if path else "", "dirty": bool(bpy.data.is_dirty)}


def home_folder():
    return savenames.default_folder(os.path.expanduser("~"))


def target_folder():
    path = current_path()
    return os.path.dirname(path) if path else home_folder()


def ready(folder):
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return False
    return True


def write(path):
    try:
        return "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=path)
    except RuntimeError:
        return False


def save():
    path = current_path()
    if path:
        try:
            done = "FINISHED" in bpy.ops.wm.save_mainfile()
        except RuntimeError:
            done = False
        return (done, where("Saved", path)) if done else (False, FAILED)
    folder = home_folder()
    if not ready(folder):
        return False, FAILED
    path = savenames.unique(folder, savenames.DEFAULT_STEM, ".blend")
    return (True, where("Saved", path)) if write(path) else (False, FAILED)


def save_version():
    path = current_path()
    if not path:
        return save()
    new = savenames.next_version(path)
    return (True, where("Saved", new)) if write(new) else (False, FAILED)


def chosen():
    picked = [o for o in bpy.context.view_layer.objects if o.select_get() and o.type == "MESH"]
    active = bpy.context.view_layer.objects.active
    if not picked and active is not None and active.type == "MESH":
        picked = [active]
    return picked


def flush(objects):
    for obj in objects:
        if obj.mode == "EDIT":
            obj.update_from_editmode()


def exporter(kind, path):
    scale = 1000.0 * bpy.context.scene.unit_settings.scale_length
    if kind == "stl":
        return bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=scale)
    if kind == "obj":
        return bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True)
    return bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True)


def select_only(objects):
    previous = [o for o in bpy.context.view_layer.objects if o.select_get()]
    for obj in previous:
        obj.select_set(False)
    for obj in objects:
        obj.select_set(True)
    return previous


def restore(obj, mode):
    if obj is not None and obj.mode != mode:
        steps.call(bpy.ops.object.mode_set, mode=mode)


def export(kind):
    if kind not in savenames.EXTENSIONS:
        return False, "Unknown export"
    objects = chosen()
    if not objects:
        return False, NOTHING
    folder = target_folder()
    if not ready(folder):
        return False, "Could not export"
    path = savenames.unique(folder, savenames.export_stem(current_path(), [o.name for o in objects]),
                            savenames.EXTENSIONS[kind])
    active = bpy.context.view_layer.objects.active
    mode = active.mode if active is not None else "OBJECT"
    flush(objects)
    previous = select_only(objects)
    try:
        done = "FINISHED" in exporter(kind, path)
    except (RuntimeError, OSError):
        done = False
    finally:
        select_only(previous)
        restore(active, mode)
    return (True, where("Exported", path)) if done else (False, "Could not export")


def run(name):
    if name == "save":
        return save()
    if name == "version":
        return save_version()
    return export(name)
