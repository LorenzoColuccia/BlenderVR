import bpy


def run_in_window(op, *args, **kwargs):
    windows = bpy.context.window_manager.windows
    if bpy.app.background or not windows:
        return False
    with bpy.context.temp_override(window=windows[0]):
        if not op.poll():
            return False
        op(*args, **kwargs)
    return True


def push(label):
    return run_in_window(bpy.ops.ed.undo_push, message=label)


def call(op, **kwargs):
    from .brush_settings import override
    with override():
        if not op.poll():
            return False
        try:
            result = op("EXEC_DEFAULT", False, **kwargs)
        except RuntimeError:
            return False
    return "FINISHED" in result
