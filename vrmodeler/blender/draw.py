import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

from ..core import overlay
from . import panel_draw

HANDLES = []
PROVIDER = {"view": None, "last_redraw": 0.0}
REDRAW_INTERVAL = 1.0 / 30.0
LINE_WIDTH = 3.0


def current():
    provider = PROVIDER["view"]
    return None if provider is None else provider()


def draw_lines(view):
    shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    viewport = gpu.state.viewport_get()
    gpu.state.depth_mask_set(False)
    for color, coords, depth in overlay.segments(view):
        gpu.state.depth_test_set("LESS_EQUAL" if depth else "NONE")
        batch = batch_for_shader(shader, "LINES", {"pos": coords})
        shader.bind()
        shader.uniform_float("viewportSize", (viewport[2], viewport[3]))
        shader.uniform_float("lineWidth", LINE_WIDTH)
        shader.uniform_float("color", color)
        batch.draw(shader)


BLADE_FILL = {"ready": (1.0, 0.65, 0.25, 0.1), "armed": (1.0, 0.3, 0.2, 0.22)}


def blade_matrix(shape):
    matrix = Matrix.Identity(4)
    for row in range(3):
        matrix[row][0] = shape["forward"][row]
        matrix[row][1] = shape["up"][row]
        matrix[row][2] = shape["side"][row]
        matrix[row][3] = shape["origin"][row]
    return matrix


SECTION_FILL = (("NONE", (1.0, 0.75, 0.3, 0.12)), ("LESS_EQUAL", (1.0, 0.75, 0.3, 0.3)))


def fan(points):
    return [p for i in range(1, len(points) - 1) for p in (points[0], points[i], points[i + 1])]


def draw_section(points):
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": fan(points)})
    shader.bind()
    for test, color in SECTION_FILL:
        gpu.state.depth_test_set(test)
        shader.uniform_float("color", color)
        batch.draw(shader)


def draw_blades(view):
    gpu.state.depth_mask_set(False)
    for shape in view.get("blades", ()):
        gpu.state.depth_test_set("LESS_EQUAL")
        rect = (0.0, -shape["half_height"], shape["length"], shape["half_height"])
        panel_draw.fill(blade_matrix(shape), [(rect, BLADE_FILL[shape["state"]], 0.0)])
        if len(shape.get("section", ())) >= 3:
            draw_section(shape["section"])


def draw_scene():
    view = current()
    if view is None:
        return
    depth_test = gpu.state.depth_test_get()
    depth_mask = gpu.state.depth_mask_get()
    gpu.state.blend_set("ALPHA")
    try:
        if view.get("panel") is not None:
            gpu.state.depth_test_set("ALWAYS")
            gpu.state.depth_mask_set(True)
            panel_draw.draw_panel(view["panel"])
        draw_blades(view)
        draw_lines(view)
        if view.get("badge") is not None:
            gpu.state.depth_test_set("NONE")
            panel_draw.draw_badge(view["badge"])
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
    y = 60.0 + size * 1.5 * len(overlay.hud_lines(view))
    for line in overlay.hud_lines(view):
        blf.position(font, 20.0, y, 0.0)
        blf.draw(font, line)
        y -= size * 1.5


def enable(provider):
    PROVIDER["view"] = provider
    if HANDLES:
        return
    space = bpy.types.SpaceView3D
    HANDLES.append(space.draw_handler_add(draw_scene, (), "WINDOW", "POST_VIEW"))
    HANDLES.append(space.draw_handler_add(draw_scene, (), "XR", "POST_VIEW"))
    HANDLES.append(space.draw_handler_add(draw_hud, (), "WINDOW", "POST_PIXEL"))


def disable():
    regions = ("WINDOW", "XR", "WINDOW")
    for handle, region in zip(HANDLES, regions):
        bpy.types.SpaceView3D.draw_handler_remove(handle, region)
    HANDLES.clear()
    PROVIDER["view"] = None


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
