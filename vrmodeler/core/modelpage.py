from . import array_spec
from .boolean_actions import OPERATIONS
from .panel import ROW, TILE, cell, glyph
from .sculptpage import clay_shape_row

EDIT_TOOLS = (("select", "Select"), ("move", "Move"), ("extrude", "Extrude Region"),
              ("inset", "Inset Faces"), ("bevel", "Bevel"))
EDIT_OPS = (("subdivide", "Subdivide"), ("fill", "Fill"), ("bridge", "Bridge Loops"),
            ("merge", "Merge"), ("dissolve", "Dissolve"), ("delete", "Delete"),
            ("duplicate", "Duplicate"), ("smooth", "Smooth Verts"), ("flip", "Flip Normals"),
            ("recalc", "Recalc Normals"), ("shade_smooth", "Shade Smooth"),
            ("shade_flat", "Shade Flat"))
PRIMITIVES = (("cube", "Cube"), ("uv_sphere", "UV Sphere"), ("ico_sphere", "Ico Sphere"),
              ("cylinder", "Cylinder"), ("cone", "Cone"), ("torus", "Torus"), ("plane", "Plane"),
              ("monkey", "Monkey"))
OBJECT_OPS = (("shade_smooth", "Shade Smooth"), ("shade_flat", "Shade Flat"),
              ("duplicate", "Duplicate"), ("apply_scale", "Apply Scale"), ("delete", "Delete"))
SELECT_MODES = ("vert", "edge", "face")
SIGNS = (("add", "Add"), ("subtract", "Subtract"))
XFORMS = (("move", "Move"), ("rotate", "Rotate"), ("scale", "Scale"), ("origin", "Origin"))
GIZMO_SPACES = (("local", "Local"), ("global", "Global"))
XAXES = (("free", "Free"), ("x", "X"), ("y", "Y"), ("z", "Z"))
XHINTS = {"move": "Hold the trigger and move the hand", "rotate": "Hold the trigger and turn the hand",
          "scale": "Hold the trigger: hand away = bigger",
          "origin": "Trigger: the origin of the selection goes to the hand"}
PRIM_TILE = 0.034


def select_card(rows, state):
    chosen = state.get("select_mode") or (True, False, False)
    rows.card("Select")
    modes = [glyph(f"smode:{i}", name, on=bool(chosen[i]), weight=0.5)
             for i, name in enumerate(SELECT_MODES)]
    rows.row(modes + [cell("extend", "Extend", "toggle", on=bool(state.get("extend"))),
                      cell("select:SELECT", "All"), cell("select:DESELECT", "None"),
                      cell("select:INVERT", "Invert")])


def tools_card(rows, state):
    rows.card("Tools")
    current = state.get("tool")
    rows.row([cell("tool:" + key, label, "tile", on=key == current, icon=("tool", key), lines=2)
              for key, label in EDIT_TOOLS], TILE)
    if current == "bevel":
        segments = state.get("segments", 1)
        rows.row([cell("segments", f"Segments {segments}", "slider", value=(segments - 1) / 7.0)])


def mesh_page(rows, state):
    select_card(rows, state)
    tools_card(rows, state)
    rows.card("Operations")
    rows.grid([cell("op:" + key, label) for key, label in EDIT_OPS], ROW, 3)


def add_card(rows, state):
    rows.card("Add Mesh")
    chosen = state.get("place")
    rows.row([cell("prim:" + key, "", "tile", on=key == chosen, icon=("prim", key), lines=0)
              for key, _ in PRIMITIVES], PRIM_TILE, len(PRIMITIVES))
    new = bool(state.get("clay_new"))
    rows.row([cell("clay:new", "New Clay", "toggle", on=new)])
    if new:
        clay_shape_row(rows, state)
        rows.row([cell("chint", "Trigger: draw the first stroke, it becomes a Clay object", "label")])
        if state.get("note"):
            rows.row([cell("cnote", state["note"], "label")])
    if chosen:
        sign = state.get("place_sign")
        rows.row([cell("primsign:" + key, label, "toggle", on=sign == key) for key, label in SIGNS])
        rows.row([cell("org:new", "Add at world origin")])
        rows.row([cell("phint", "Trigger places it. Right stick: size", "label")])
        if state.get("place_note"):
            rows.row([cell("pnote", state["place_note"], "label")])


def xform_card(rows, state):
    chosen = state.get("xform")
    rows.card("Transform")
    rows.row([cell("xf:" + key, label, "tile", on=key == chosen, icon=("tool", key), lines=2)
              for key, label in XFORMS], TILE)
    rows.row([cell("gizmo-label", "Gizmo", "label", weight=1.0)]
             + [cell("gizmo:" + key, label, "toggle", on=state.get("gizmo") == key, weight=1.5)
                for key, label in GIZMO_SPACES])
    rows.row([cell("ghint", "Right stick click: local, global, off", "label")])
    if chosen:
        if chosen != "origin":
            rows.row([cell("xfaxis:" + key, label, "toggle", on=state.get("xform_axis") == key)
                      for key, label in XAXES])
        rows.row([cell("xhint", XHINTS[chosen], "label")])
        if state.get("xform_note"):
            rows.row([cell("xnote", state["xform_note"], "label")])


def object_page(rows, state):
    add_card(rows, state)
    xform_card(rows, state)
    origin_card(rows, state)
    rows.card("Object")
    rows.grid([cell("obj:" + key, label, enabled=bool(state.get("can_edit")))
               for key, label in OBJECT_OPS], ROW, 2)
    boolean_card(rows, state)
    array_card(rows, state)


def origin_card(rows, state):
    rows.card("Origin")
    ready = bool(state.get("can_edit"))
    rows.row([cell("org:geometry", "To Geometry", enabled=ready),
              cell("org:world", "To World Origin", enabled=ready)])
    rows.row([cell("hint", "To World Origin moves the selected objects as a group", "label")])


def boolean_card(rows, state):
    rows.card("Boolean")
    ready = bool(state.get("can_edit"))
    rows.row([cell("bool:" + key, label, enabled=ready) for key, label in OPERATIONS])
    rows.row([cell("hint", "Keeps the selected object: uses a second selected one or the nearest", "label")])
    if state.get("bool_note"):
        rows.row([cell("note", state["bool_note"], "label")])


def array_slider(info, prop):
    return cell("arr:" + prop, array_spec.text(prop, info[prop]), "slider",
                value=array_spec.to_unit(prop, info[prop], info.get("size", 1.0)))


def array_card(rows, state):
    info = state.get("array")
    ready = bool(state.get("can_edit"))
    mode = info["mode"] if info else None
    rows.card("Array")
    buttons = [cell("arr:" + key, label, "toggle", on=mode == key, enabled=ready)
               for key, label in array_spec.MODES]
    if info:
        buttons += [cell("arr:apply", "Apply"), cell("arr:remove", "Remove")]
    rows.row(buttons)
    if info:
        rows.row([array_slider(info, "count"),
                  array_slider(info, "spacing" if mode == array_spec.LINEAR else "angle")])
        if mode == array_spec.CIRCULAR:
            rows.row([array_slider(info, "radius")])
        rows.row([cell("axis-label", "Axis", "label")] +
                 [cell(f"arr:axis:{i}", name, "toggle", on=info["axis"] == i)
                  for i, name in enumerate(array_spec.AXES)] +
                 [cell("arr:flip", "Flip", "toggle", on=info["sign"] < 0)])
    if state.get("array_note"):
        rows.row([cell("array-note", state["array_note"], "label")])
