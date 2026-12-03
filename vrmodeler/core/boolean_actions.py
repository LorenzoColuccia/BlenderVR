OPERATIONS = (("UNION", "Bool +"), ("DIFFERENCE", "Bool -"), ("INTERSECT", "Intersect"))
LABELS = dict(OPERATIONS)
SHORTCUTS = {"bool_add": "UNION", "bool_sub": "DIFFERENCE"}
NEED_OBJECT = "Booleans need Object Mode"


def run(scene, log, tools, operation):
    if scene.current_mode() != "OBJECT":
        tools.bool_note = NEED_OBJECT
        return False
    done, text = scene.boolean(operation)
    tools.bool_note = text
    if done and scene.undo_push(LABELS[operation]):
        log.push("object", 1)
    return bool(done)
