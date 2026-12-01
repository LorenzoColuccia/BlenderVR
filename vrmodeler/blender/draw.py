import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

from ..core import overlay

HANDLES = []
PROVIDER = {"view": None, "last_redraw": 0.0}
REDRAW_INTERVAL = 1.0 / 30.0
LINE_WIDTH = 3.0


def current():
    provider = PROVIDER["view"]
    return None if provider is None else provider()


def draw_lines():
    view = current()
    if view is None:
        return
    shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    viewport = gpu.state.viewport_get()
    gpu.state.blend_set("ALPHA")
    for color, coords in overlay.segments(view):
        batch = batch_for_shader(shader, "LINES", {"pos": coords})
        shader.bind()
        shader.uniform_float("viewportSize", (viewport[2], viewport[3]))
        shader.uniform_float("lineWidth", LINE_WIDTH)
        shader.uniform_float("color", color)
        batch.draw(shader)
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
    HANDLES.append(space.draw_handler_add(draw_lines, (), "WINDOW", "POST_VIEW"))
    HANDLES.append(space.draw_handler_add(draw_lines, (), "XR", "POST_VIEW"))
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
