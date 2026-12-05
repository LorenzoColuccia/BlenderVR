from .boolean_actions import OPERATIONS
from .panel import ROW, TILE, cell, glyph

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


def object_page(rows, state):
    rows.card("Add Mesh")
    rows.grid([cell("add:" + key, label) for key, label in PRIMITIVES], ROW, 4)
    rows.card("Object")
    rows.grid([cell("obj:" + key, label, enabled=bool(state.get("can_edit")))
               for key, label in OBJECT_OPS], ROW, 2)
    boolean_card(rows, state)


def boolean_card(rows, state):
    rows.card("Boolean")
    ready = bool(state.get("can_edit"))
    rows.row([cell("bool:" + key, label, enabled=ready) for key, label in OPERATIONS])
    rows.row([cell("hint", "Keeps the selected object: uses a second selected one or the nearest", "label")])
    if state.get("bool_note"):
        rows.row([cell("note", state["bool_note"], "label")])
