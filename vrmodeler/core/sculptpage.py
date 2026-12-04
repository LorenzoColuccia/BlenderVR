from . import (
    color_actions,
    deform_spec,
    dyntopo_actions,
    metro_actions,
    metro_spec,
    multires_actions,
    stabilizer,
    voxel,
)
from .panel import ROW, TILE, TILE1, cell, radius_unit
from .sculpt_actions import voxel_unit
from .toolstate import BRUSH, DEFORM, KNIFE, METRO, SHAPE

FAVORITES = ("Draw", "Clay", "Clay Strips", "Clay Thumb", "Smooth", "Grab", "Snake Hook",
             "Flatten/Contrast", "Pinch/Magnify", "Inflate/Deflate", "Crease Polish", "Mask")
SCULPT_TOOLS = (("brush", "Brush"), ("shape", "Shape"), ("line_project", "Line Project"),
                ("line_trim", "Line Trim"), ("line_mask", "Line Mask"), ("knife", "Knife"),
                ("deform", "Deform"), ("metro", "Metro"))
MASK_OPS = (("clear", "Clear"), ("invert", "Invert"), ("fill", "Fill"), ("smooth", "Smooth"),
            ("sharpen", "Sharpen"), ("grow", "Grow"), ("shrink", "Shrink"),
            ("contrast_up", "Contrast +"), ("contrast_down", "Contrast -"))
AXES = "XYZ"
FAVORITES_WIDTH = 0.056
ALL_WIDTH = 0.07


def tool_icon(key, state):
    if key == BRUSH:
        return ("brush", state.get("brush"))
    return ("tool", "shape_cube" if key == SHAPE and state.get("shape") == "cube" else key)


def brush_sliders(rows, state):
    radius = state.get("radius", 0.05)
    strength = state.get("strength")
    cells = [cell("radius", f"Radius {radius * 100.0:.1f} cm", "slider", value=radius_unit(radius)),
             cell("strength", "Strength" if strength is None else f"Strength {strength:.2f}",
                  "slider", value=strength or 0.0, enabled=strength is not None)]
    length = state.get("stabilizer")
    if length is not None:
        cells.append(cell("stabilize", stabilizer.label(length), "slider",
                          value=stabilizer.length_unit(length)))
    rows.row(cells)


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


def knife_settings(rows):
    rows.row([cell("hint", "Hold the trigger and draw a curve in the air", "label")])
    rows.row([cell("hint2", "The beam cuts the object in two. A closed loop cuts out a piece", "label")])


def metro_settings(rows, state):
    count = state.get("rulers", 0)
    rows.row([cell("hint", metro_spec.HINT, "label")])
    last = metro_actions.last_text(state.get("ruler_list") or ())
    if last:
        rows.row([cell("ruler-last", last, "label")])
    rows.row([cell("metroback", "Remove last", enabled=count > 0),
              cell("metroclear", f"Clear all ({count})", enabled=count > 0)])


def deform_settings(rows, state):
    radius = state.get("radius", 0.05)
    distance = state.get("deform_distance", 0.3)
    strength = state.get("deform_strength", 1.0)
    rows.row([cell("radius", f"Radius {radius * 100.0:.1f} cm", "slider", value=radius_unit(radius)),
              cell("deform_distance", deform_spec.text("distance", distance), "slider",
                   value=deform_spec.to_unit("distance", distance)),
              cell("deform_strength", deform_spec.text("strength", strength), "slider",
                   value=deform_spec.to_unit("strength", strength))])
    rows.row([cell("deformrot", "Rotation", "toggle", on=state.get("deform_rotate", True)),
              cell("deformflow", "Continuous", "toggle", on=state.get("deform_continuous", False)),
              cell("deformnormal", "Normal", "toggle", on=state.get("deform_normal", False)),
              cell("deformfall", deform_spec.falloff_text(state.get("deform_falloff")), weight=1.4)])
    rows.row([cell("hint", "Geometry in the sphere + trigger: move or turn the hand", "label")])


def mirror_row(rows, state):
    direction = state.get("direction")
    mirror = state.get("mirror")
    cells = [cell("direction", (direction or "-").replace("_", " ").title(),
                  enabled=state.get("tool", BRUSH) == BRUSH and direction is not None, weight=2.0),
             cell("mirror-label", "Mirror", "label", weight=1.2)]
    cells += [cell("mirror:" + axis, axis, "toggle", on=bool(mirror and mirror[i]),
                   enabled=mirror is not None) for i, axis in enumerate(AXES)]
    rows.row(cells)


def tool_card(rows, state):
    tool = state.get("tool", BRUSH)
    rows.card("Tool")
    rows.grid([cell("tool:" + key, label, "tile", on=key == tool, icon=tool_icon(key, state))
               for key, label in SCULPT_TOOLS], TILE1, 4)
    if tool == BRUSH:
        brush_sliders(rows, state)
    elif tool == SHAPE:
        shape_settings(rows, state)
    elif tool == KNIFE:
        knife_settings(rows)
    elif tool == DEFORM:
        deform_settings(rows, state)
    elif tool == METRO:
        metro_settings(rows, state)
    else:
        rows.row([cell("hint", dict(SCULPT_TOOLS).get(tool, "Tool") + ": aim and pull the trigger", "label")])
    mirror_row(rows, state)


def remesh_card(rows, state):
    size = state.get("voxel")
    if size is None:
        return
    rows.card("Remesh")
    rows.row([cell("voxel", voxel.label(size, state.get("voxel_faces")), "slider",
                   value=voxel_unit(size), weight=2.5), cell("remesh", "Remesh", weight=1.5)])
    if state.get("note"):
        rows.row([cell("note", state["note"], "label")])


def brush_tiles(names, current, tool):
    return [cell("brush:" + name, name, "tile", on=tool == BRUSH and name == current,
                 icon=("brush", name), lines=2) for name in names]


def brushes_card(rows, state):
    catalog = state.get("catalog") or ()
    expanded = bool(state.get("expanded")) and bool(catalog)
    rows.card("Brushes", [(cell("brushes:fav", "Favorites", "toggle", on=not expanded),
                           FAVORITES_WIDTH),
                          (cell("brushes:all", "All Brushes", "toggle", on=expanded,
                                enabled=bool(catalog)), ALL_WIDTH)])
    brush, tool = state.get("brush") or "-", state.get("tool", BRUSH)
    if expanded:
        names = [name for name, _ in catalog]
        tab = state.get("cat") if state.get("cat") in names else names[0]
        rows.row([cell("cat:" + name, name, "toggle", on=name == tab, weight=len(name) + 4.0)
                  for name in names])
        rows.grid(brush_tiles(dict(catalog)[tab], brush, tool), TILE)
    else:
        rows.grid(brush_tiles(FAVORITES, brush, tool), TILE)


def brushes_page(rows, state):
    tool_card(rows, state)
    brushes_card(rows, state)
    color_actions.card(rows, state)
    remesh_card(rows, state)
    dyntopo_actions.card(rows, state)
    multires_actions.card(rows, state)


def mask_page(rows, state):
    tool, brush = state.get("tool"), state.get("brush")
    rows.card("Brush")
    brush_sliders(rows, state)
    rows.card("Paint mask")
    rows.row([cell("maskbrush", "Mask Brush", "toggle", on=tool == BRUSH and brush == "Mask"),
              cell("tool:line_mask", "Line Mask", "toggle", on=tool == "line_mask")])
    rows.card("Change mask")
    rows.grid([cell("maskop:" + key, label) for key, label in MASK_OPS], ROW, 3)
    rows.card("Use mask")
    rows.row([cell("maskop:extract", "Extract"), cell("maskop:slice", "Slice")])
