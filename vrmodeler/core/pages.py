from . import imagepage, lookpage, modpage, settingspage, stabilizer, voxel
from .sculpt_actions import voxel_unit
from .panel import ROW, cell, glyph, radius_unit
from .toolstate import BRUSH, SHAPE

FAVORITES = ("Draw", "Clay", "Clay Strips", "Clay Thumb", "Smooth", "Grab", "Snake Hook",
             "Flatten/Contrast", "Pinch/Magnify", "Inflate/Deflate", "Crease Polish", "Mask")
SCULPT_TOOLS = (("brush", "Brush"), ("shape", "Shape"), ("line_project", "Line Project"),
                ("line_trim", "Line Trim"), ("line_mask", "Line Mask"))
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
AXES = "XYZ"
SELECT_MODES = ("vert", "edge", "face")
MODE_NAMES = {"OBJECT": "Object Mode", "SCULPT": "Sculpt Mode", "EDIT": "Edit Mode"}


TAB_GLYPHS = {"Mask": "mask", "Mesh": "mesh", "Object": "object", "Images": "picture",
              "Modifiers": "wrench", "Look": "look", "Settings": "gear"}


def tab_icon(name, state):
    if name == "Brushes":
        return ("brush", state.get("brush") or "Draw")
    return ("glyph", TAB_GLYPHS.get(name, "grid"))


def tool_icon(key, state):
    if key == BRUSH:
        return ("brush", state.get("brush"))
    return ("tool", "shape_cube" if key == SHAPE and state.get("shape") == "cube" else key)


def toolbar(state):
    mode = state.get("mode")
    if mode == "SCULPT":
        return [(key, label, tool_icon(key, state)) for key, label in SCULPT_TOOLS]
    if mode == "EDIT":
        return [(key, label, ("tool", key)) for key, label in EDIT_TOOLS]
    return []


def shape_settings(rows, state):
    radius = state.get("radius", 0.05)
    cube = state.get("shape") == "cube"
    subtract = state.get("sign") == "subtract"
    rows.row([cell("radius", f"Radius {radius * 100.0:.1f} cm", "slider",
                   value=radius_unit(radius), weight=2.0),
              cell("shape:sphere", "Sphere", "toggle", on=not cube),
              cell("shape:cube", "Cube", "toggle", on=cube)])
    rows.row([cell("sign:add", "Add", "toggle", on=not subtract),
              cell("sign:subtract", "Subtract", "toggle", on=subtract)])


def sculpt_settings(rows, state):
    tool = state.get("tool", BRUSH)
    if tool == BRUSH:
        radius = state.get("radius", 0.05)
        strength = state.get("strength")
        rows.row([cell("radius", f"Radius {radius * 100.0:.1f} cm", "slider",
                       value=radius_unit(radius)),
                  cell("strength", "Strength" if strength is None else f"Strength {strength:.2f}",
                       "slider", value=strength or 0.0, enabled=strength is not None)])
        length = state.get("stabilizer")
        if length is not None:
            rows.row([cell("stabilize", stabilizer.label(length), "slider",
                           value=stabilizer.length_unit(length))])
    elif tool == SHAPE:
        shape_settings(rows, state)
    else:
        rows.row([cell("hint", dict(SCULPT_TOOLS)[tool] + ": aim and pull the trigger", "label")])
    size = state.get("voxel")
    if size is not None:
        text = voxel.label(size, state.get("voxel_faces"))
        rows.row([cell("voxel", text, "slider", value=voxel_unit(size), weight=2.5),
                  cell("remesh", "Remesh", weight=1.5)])
        if state.get("note"):
            rows.row([cell("note", state["note"], "label")])
    direction = state.get("direction")
    mirror = state.get("mirror")
    toggles = [cell("direction", (direction or "-").replace("_", " ").title(),
                    enabled=tool == BRUSH and direction is not None, weight=2.0)]
    toggles += [cell("mirror:" + axis, axis, "toggle", on=bool(mirror and mirror[i]),
                     enabled=mirror is not None) for i, axis in enumerate(AXES)]
    rows.row(toggles)


def edit_settings(rows, state):
    chosen = state.get("select_mode") or (True, False, False)
    modes = [glyph(f"smode:{i}", name, on=bool(chosen[i]), weight=0.5)
             for i, name in enumerate(SELECT_MODES)]
    rows.row(modes + [cell("extend", "Extend", "toggle", on=bool(state.get("extend"))),
                      cell("select:SELECT", "All"), cell("select:DESELECT", "None"),
                      cell("select:INVERT", "Invert")])
    if state.get("tool") == "bevel":
        segments = state.get("segments", 1)
        rows.row([cell("segments", f"Segments {segments}", "slider", value=(segments - 1) / 7.0)])


def tool_settings(rows, state):
    mode = state.get("mode")
    if mode == "SCULPT":
        sculpt_settings(rows, state)
    elif mode == "EDIT":
        edit_settings(rows, state)


def brush_tiles(names, current, tool):
    return [cell("brush:" + name, name, "tile", on=tool == BRUSH and name == current,
                 icon=("brush", name)) for name in names]


def brushes_page(rows, state):
    catalog = state.get("catalog") or ()
    expanded = bool(state.get("expanded")) and bool(catalog)
    rows.row([cell("brushes:fav", "Favorites", "toggle", on=not expanded),
              cell("brushes:all", "All Brushes", "toggle", on=expanded, enabled=bool(catalog))])
    brush, tool = state.get("brush") or "-", state.get("tool", BRUSH)
    if expanded:
        names = [name for name, _ in catalog]
        tab = state.get("cat") if state.get("cat") in names else names[0]
        rows.row([cell("cat:" + name, name, "toggle", on=name == tab) for name in names])
        rows.grid(brush_tiles(dict(catalog)[tab], brush, tool))
    else:
        rows.grid(brush_tiles(FAVORITES, brush, tool))


MASK_OPS = (("clear", "Clear"), ("invert", "Invert"), ("fill", "Fill"), ("smooth", "Smooth"),
            ("sharpen", "Sharpen"), ("grow", "Grow"), ("shrink", "Shrink"),
            ("contrast_up", "Contrast +"), ("contrast_down", "Contrast -"))


def mask_page(rows, state):
    tool, brush = state.get("tool"), state.get("brush")
    rows.row([cell("heading", "Paint mask", "heading")], ROW * 0.8)
    rows.row([cell("maskbrush", "Mask Brush", "toggle", on=tool == BRUSH and brush == "Mask"),
              cell("tool:line_mask", "Line Mask", "toggle", on=tool == "line_mask")])
    rows.row([cell("heading2", "Change mask", "heading")], ROW * 0.8)
    rows.grid([cell("maskop:" + key, label) for key, label in MASK_OPS], ROW, 3)
    rows.row([cell("heading3", "Use mask", "heading")], ROW * 0.8)
    rows.row([cell("maskop:extract", "Extract"), cell("maskop:slice", "Slice")])


def mesh_page(rows, state):
    rows.grid([cell("op:" + key, label) for key, label in EDIT_OPS], ROW, 3)


def object_page(rows, state):
    rows.row([cell("heading", "Add Mesh", "heading")], ROW * 0.8)
    rows.grid([cell("add:" + key, label) for key, label in PRIMITIVES], ROW, 4)
    rows.row([cell("heading2", "Object", "heading")], ROW * 0.8)
    rows.grid([cell("obj:" + key, label, enabled=bool(state.get("can_edit")))
               for key, label in OBJECT_OPS], ROW, 2)


PAGES = {"Brushes": brushes_page, "Mask": mask_page, "Mesh": mesh_page, "Object": object_page,
         "Modifiers": modpage.rows, "Images": imagepage.rows, "Look": lookpage.rows,
         "Settings": settingspage.rows}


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


