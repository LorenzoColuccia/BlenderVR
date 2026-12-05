import bpy

from . import edit_overlay, runtime, surface
from ..core.actionspec import LEFT
from ..core.commands import set_transforms


def repeat(op, count):
    done = 0
    for _ in range(count):
        if not op.poll():
            break
        op()
        done += 1
    return done


def run(kind, op):
    surface.mark_changed()
    edit_overlay.mark_changed()
    current = runtime.current()
    if current is None:
        repeat(op, 1)
        return
    action, value = current.session.history(kind)
    if action == "blender":
        repeat(op, value)
    elif action == "transforms":
        set_transforms(current.scene, value)
    elif action == "values":
        for name, prop, item in value:
            current.scene.modifier_set(name, prop, item)


class VRMODELER_OT_undo(bpy.types.Operator):
    bl_idname = "vrmodeler.undo"
    bl_label = "VR Undo"
    bl_description = "Undo the last VR action; a whole sculpt stroke counts as one"

    def execute(self, context):
        run("undo", bpy.ops.ed.undo)
        return {"FINISHED"}


class VRMODELER_OT_redo(bpy.types.Operator):
    bl_idname = "vrmodeler.redo"
    bl_label = "VR Redo"
    bl_description = "Redo the last undone VR action; a whole sculpt stroke counts as one"

    def invoke(self, context, event):
        xr = getattr(event, "xr", None)
        if xr is not None and xr.user_path == LEFT:
            return {"CANCELLED"}
        return self.execute(context)

    def execute(self, context):
        run("redo", bpy.ops.ed.redo)
        return {"FINISHED"}


class VRMODELER_OT_shortcut(bpy.types.Operator):
    bl_idname = "vrmodeler.shortcut"
    bl_label = "VR Shortcut"
    bl_description = "Run the undo or redo assigned to this controller button"

    def invoke(self, context, event):
        xr = getattr(event, "xr", None)
        current = runtime.current()
        if xr is None or current is None:
            return {"CANCELLED"}
        hand = "left" if xr.user_path == LEFT else "right"
        action = current.session.shortcuts.resolve(hand, xr.action)
        if action == "undo":
            run("undo", bpy.ops.ed.undo)
        elif action == "redo":
            run("redo", bpy.ops.ed.redo)
        else:
            return {"CANCELLED"}
        return {"FINISHED"}


CLASSES = (VRMODELER_OT_undo, VRMODELER_OT_redo, VRMODELER_OT_shortcut)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
