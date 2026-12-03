from . import (
    collectionpage,
    imagepage,
    lookpage,
    modelpage,
    modpage,
    sculptpage,
    settingspage,
)
from .sculptpage import AXES, FAVORITES, SCULPT_TOOLS
from .toolstate import BRUSH, SHAPE

MODE_NAMES = {"OBJECT": "Object Mode", "SCULPT": "Sculpt Mode", "EDIT": "Edit Mode"}
PAGES = {"Brushes": sculptpage.brushes_page, "Mask": sculptpage.mask_page,
         "Mesh": modelpage.mesh_page, "Object": modelpage.object_page,
         "Modifiers": modpage.rows, "Images": imagepage.rows, "Look": lookpage.rows,
         "Settings": settingspage.rows, "Collection": collectionpage.rows}
__all__ = ["AXES", "FAVORITES", "PAGES", "SCULPT_TOOLS", "page", "status"]


def page(rows, state):
    function = PAGES.get(state.get("page"))
    if function is not None:
        function(rows, state)


def status(state):
    mode = state.get("mode") or "OBJECT"
    parts = [MODE_NAMES.get(mode, mode.title())]
    if state.get("object"):
        parts.append(state["object"])
    if mode == "SCULPT" and state.get("tool", BRUSH) == BRUSH:
        parts.append("{} {:.1f} cm".format(state.get("brush") or "-",
                                          state.get("radius", 0.0) * 100.0))
    elif mode == "SCULPT" and state.get("tool") == SHAPE:
        parts.append("Shape {} {} {:.1f} cm".format(
            "Cube" if state.get("shape") == "cube" else "Sphere",
            "Sub" if state.get("sign") == "subtract" else "Add", state.get("radius", 0.0) * 100.0))
    elif mode == "SCULPT":
        parts.append(dict(SCULPT_TOOLS).get(state.get("tool"), ""))
    if mode == "EDIT" and state.get("counts"):
        parts.append("Verts {}/{}".format(*state["counts"]))
    return "  |  ".join(parts)
