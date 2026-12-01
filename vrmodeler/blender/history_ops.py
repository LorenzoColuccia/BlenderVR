import bpy

from . import runtime


def steps(kind):
    current = runtime.current()
    if current is None:
        return 1
    log = current.session.undo_log
    return log.undo_steps() if kind == "undo" else log.redo_steps()


def repeat(op, count):
    done = 0
    for _ in range(count):
        if not op.poll():
            break
        op()
        done += 1
    return done


class VRMODELER_OT_undo(bpy.types.Operator):
    bl_idname = "vrmodeler.undo"
    bl_label = "VR Undo"
    bl_description = "Undo the last VR action; a whole sculpt stroke counts as one"

    def execute(self, context):
        repeat(bpy.ops.ed.undo, steps("undo"))
        return {"FINISHED"}


class VRMODELER_OT_redo(bpy.types.Operator):
    bl_idname = "vrmodeler.redo"
    bl_label = "VR Redo"
    bl_description = "Redo the last undone VR action; a whole sculpt stroke counts as one"

    def execute(self, context):
        repeat(bpy.ops.ed.redo, steps("redo"))
        return {"FINISHED"}


CLASSES = (VRMODELER_OT_undo, VRMODELER_OT_redo)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
