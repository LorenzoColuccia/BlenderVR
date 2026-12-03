import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

from ..core import overlay, voxel
from . import edit_overlay, gpu_draw, image_overlay, lens, panel_draw, surface

HANDLES = []
PROVIDER = {"view": None, "last_redraw": 0.0}
ERRORS = {}
MAX_DRAW_ERRORS = 20
REDRAW_INTERVAL = 1.0 / 30.0
LINE_WIDTH = 3.0


def current():
    provider = PROVIDER["view"]
    return None if provider is None else provider()


def stroke(shader, viewport, color, coords, depth, width):
    gpu.state.depth_test_set("LESS_EQUAL" if depth else "NONE")
    batch = batch_for_shader(shader, "LINES", {"pos": coords})
    shader.bind()
    shader.uniform_float("viewportSize", (viewport[2], viewport[3]))
    shader.uniform_float("lineWidth", width)
    shader.uniform_float("color", color)
    batch.draw(shader)


def draw_lines(view):
    shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    viewport = gpu.state.viewport_get()
    gpu.state.depth_mask_set(False)
    for color, coords, depth in overlay.segments(view):
        stroke(shader, viewport, color, coords, depth, LINE_WIDTH)


def draw_voxels(view):
    if view.get("voxel") is None:
        return
    shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    viewport = gpu.state.viewport_get()
    gpu.state.depth_mask_set(False)
    for color, coords, depth, width in voxel.segments(view["voxel"]):
        stroke(shader, viewport, color, coords, depth, width)


BLADE_FILL = {"ready": (1.0, 0.65, 0.25, 0.1), "armed": (1.0, 0.3, 0.2, 0.22)}


def blade_matrix(shape):
    matrix = Matrix.Identity(4)
    for row in range(3):
        matrix[row][0] = shape["forward"][row]
        matrix[row][1] = shape["up"][row]
        matrix[row][2] = shape["normal"][row]
        matrix[row][3] = shape["origin"][row]
    return matrix


def draw_blades(view):
    gpu.state.depth_mask_set(False)
    for shape in view.get("blades", ()):
        gpu.state.depth_test_set("LESS_EQUAL")
        rect = (0.0, -shape["half_height"], shape["length"], shape["half_height"])
        gpu_draw.fill(blade_matrix(shape), [(rect, BLADE_FILL[shape["state"]], 0.0)])


def draw_panel(view):
    if view.get("panel") is not None:
        gpu.state.depth_test_set("ALWAYS")
        gpu.state.depth_mask_set(True)
        panel_draw.draw_panel(view["panel"])


def draw_badge(view):
    if view.get("badge") is not None:
        gpu.state.depth_test_set("NONE")
        panel_draw.draw_badge(view["badge"])


def note_error(name, error):
    text = f"{name}: {type(error).__name__}: {error}"
    if text not in ERRORS and len(ERRORS) >= MAX_DRAW_ERRORS:
        text = "other draw errors"
    if text not in ERRORS:
        print(f"VR Modeler draw error, {text}")
    ERRORS[text] = ERRORS.get(text, 0) + 1


def guarded(name, function, *args):
    gpu.state.blend_set("ALPHA")
    try:
        function(*args)
    except Exception as error:
        note_error(name, error)


def draw_scene(region):
    view = current()
    if view is None:
        return
    depth_test = gpu.state.depth_test_get()
    depth_mask = gpu.state.depth_mask_get()
    gpu.state.blend_set("ALPHA")
    try:
        guarded("panel", draw_panel, view)
        guarded("images", image_overlay.draw, view, region)
        guarded("surface", surface.draw, view, region)
        guarded("lens", lens.draw, view, region)
        guarded("edit", edit_overlay.draw, view, region)
        guarded("blades", draw_blades, view)
        guarded("lines", draw_lines, view)
        guarded("voxels", draw_voxels, view)
        guarded("badge", draw_badge, view)
    finally:
        gpu.state.depth_test_set(depth_test)
        gpu.state.depth_mask_set(depth_mask)
        gpu.state.blend_set("NONE")


def draw_hud():
    view = current()
    if view is None:
        return
    font = 0
    size = 13 * bpy.context.preferences.system.ui_scale
    blf.size(font, size)
    blf.color(font, 1.0, 1.0, 1.0, 0.9)
    lines = overlay.hud_lines(view) + draw_problems()
    y = 60.0 + size * 1.5 * len(lines)
    for line in lines:
        blf.position(font, 20.0, y, 0.0)
        blf.draw(font, line)
        y -= size * 1.5


def draw_problems():
    lines = [f"draw error x{count}: {text[:90]}" for text, count in list(ERRORS.items())[:2]]
    if surface.STATE["failed"]:
        lines.append(f"surface overlay off: {surface.STATE['failed'][:90]}")
    if lens.STATE["failed"]:
        lines.append(f"lens off: {lens.STATE['failed'][:90]}")
    return lines


def enable(provider):
    PROVIDER["view"] = provider
    if HANDLES:
        return
    space = bpy.types.SpaceView3D
    HANDLES.append(space.draw_handler_add(draw_scene, ("WINDOW",), "WINDOW", "POST_VIEW"))
    HANDLES.append(space.draw_handler_add(draw_scene, ("XR",), "XR", "POST_VIEW"))
    HANDLES.append(space.draw_handler_add(draw_hud, (), "WINDOW", "POST_PIXEL"))


def disable():
    regions = ("WINDOW", "XR", "WINDOW")
    for handle, region in zip(HANDLES, regions):
        bpy.types.SpaceView3D.draw_handler_remove(handle, region)
    HANDLES.clear()
    PROVIDER["view"] = None
    lens.release()


def tag_redraw(force=False):
    now = time.perf_counter()
    if not force and now - PROVIDER["last_redraw"] < REDRAW_INTERVAL:
        return
    PROVIDER["last_redraw"] = now
    wm = bpy.context.window_manager
    if wm is None:
        return
    for window in wm.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()
