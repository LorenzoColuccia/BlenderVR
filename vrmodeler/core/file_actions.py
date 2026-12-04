from .panel import cell

EXPORTS = (("stl", "STL"), ("glb", "GLB"), ("obj", "OBJ"))
SHORTCUTS = {"save": "save", "save_version": "version"}
UNSAVED = "Not saved yet"


def title(info):
    if not info or not info.get("name"):
        return UNSAVED
    return info["name"] + (" *" if info.get("dirty") else "")


def card(rows, state):
    info = state.get("file") or {}
    rows.card("File")
    rows.row([cell("filename", title(info), "label")])
    rows.row([cell("fileop:save", "Save"), cell("fileop:version", "Save new version")])
    rows.row([cell("export-label", "Export selected", "label", weight=1.6)]
             + [cell("fileop:" + key, label) for key, label in EXPORTS])
    if info.get("note"):
        rows.row([cell("file-note", info["note"], "label")])


def run(scene, tools, name):
    done, text = scene.file_op(name)
    tools.file_note = text
    return done


def on_file(menu, name, item):
    run(menu.scene, menu.tools, name)


def shortcut(session, action):
    run(session.scene, session.tool_state, SHORTCUTS[action])
    session.tool_state.note = session.tool_state.file_note


HANDLERS = {"fileop": on_file}
