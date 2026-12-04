from .panel import cell, glyph

PAGE_ROWS = 8
TOOL_WIDTH = 0.024
KIND_GLYPHS = {"MESH": "mesh", "CAMERA": "object_camera", "LIGHT": "object_light",
               "EMPTY": "object_empty", "IMAGE": "picture"}


def object_row(rows, entry, editable):
    name = entry["name"]
    shown = entry.get("show", True)
    rows.row([cell("osel:" + name, name, on=entry.get("selected", False),
                   enabled=editable and entry.get("pick", True), weight=6.0,
                   icon=("glyph", KIND_GLYPHS.get(entry.get("type"), "object"))),
              glyph("oshow:" + name, "eye" if shown else "eye_off", on=shown,
                    enabled=entry.get("hideable", True)),
              glyph("orender:" + name, "render" if entry.get("render", True) else "render_off",
                    on=entry.get("render", True))])


def pager(rows, info):
    first = info["start"]
    last = first + len(info["rows"])
    rows.row([glyph("opage:-1", "left", enabled=first > 0),
              cell("opage-label", f"{first + 1}-{last} of {info['total']}", "label", weight=4.0),
              glyph("opage:1", "right", enabled=last < info["total"])])


def rows(rows_, state):
    info = state.get("outliner")
    if not info:
        rows_.card("Collection")
        rows_.row([cell("empty", "This collection is gone", "label")])
        return
    shown = info.get("show", True)
    rendered = info.get("render", True)
    rows_.card(info["name"], tools=[
        (glyph("cshow", "eye" if shown else "eye_off", on=shown), TOOL_WIDTH),
        (glyph("crender", "render" if rendered else "render_off", on=rendered), TOOL_WIDTH)])
    editable = state.get("mode") == "OBJECT"
    for entry in info["rows"]:
        object_row(rows_, entry, editable)
    if not info["rows"]:
        rows_.row([cell("empty", "No objects", "label")])
    if info["total"] > len(info["rows"]) or info["start"] > 0:
        pager(rows_, info)
    rows_.end()
    rows_.card("Selection")
    rows_.row([cell("cmove", "Move selection here",
                    enabled=editable and bool(state.get("selected_count"))),
               cell("cactive", "New objects here", "toggle", on=info.get("active", False))])
    rows_.row([cell("cdelete", "Delete this collection (objects move up)",
                    enabled=editable and not info.get("root", False))])
    rows_.end()
