import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from render_panel import write_png
from render_ring import EYE, HEIGHT, WIDTH, look_at, make_sphere, perspective

from vrmodeler.blender import draw, shape_ops, surface
from vrmodeler.core import shape_lines, shapes

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
RADIUS = 0.06
LIGHT = np.array([-0.4, -0.7, 0.6])
ARC = [(0.34 * math.sin(a), -0.2, 0.34 * math.cos(a)) for a in np.linspace(-0.9, 0.9, 30)]


def item(kind, sign, center, points=(), state="ready"):
    return {"side": "right", "center": center, "right": RIGHT, "up": UP, "kind": kind, "sign": sign,
            "radius": RADIUS, "state": state, "points": list(points)}


def draw_mesh(obj):
    positions, _, triangles = surface.mesh_arrays(obj)
    corners = positions[triangles]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    shade = 0.25 + 0.6 * np.clip(normal @ LIGHT / np.linalg.norm(LIGHT), 0.0, 1.0)
    colors = np.repeat(shade, 3)[:, None] * np.ones((1, 3))
    colors = np.concatenate([colors, np.ones((len(colors), 1))], axis=1).astype(np.float32)
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": corners.reshape(-1, 3).astype(np.float32),
                                              "color": colors})
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    shader.bind()
    batch.draw(shader)


def render(obj, name, folder, items=()):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.08, 0.08, 0.1, 1.0), depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            draw_mesh(obj)
            shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            viewport = gpu.state.viewport_get()
            gpu.state.depth_mask_set(False)
            for found in items:
                draw.stroke(shader, viewport, shape_lines.color(found), shape_lines.lines(found),
                            False, draw.LINE_WIDTH)
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    path = os.path.join(folder, f"shape_{name}.png")
    write_png(path, WIDTH, HEIGHT, list(buffer))
    return path


def apply(kind, sign, points):
    done = shape_ops.apply(shapes.build(kind, points, RIGHT, UP, RADIUS), sign)
    print(kind, sign, len(points), done)


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    obj = make_sphere()
    bpy.ops.ed.undo_push(message="init")
    print(render(obj, "ghost_ball_add", folder, [item("sphere", "add", (0.0, -0.3, 0.0))]))
    print(render(obj, "ghost_cube_subtract", folder, [item("cube", "subtract", (0.1, -0.29, 0.05))]))
    print(render(obj, "stroke_tube", folder,
                 [item("sphere", "add", ARC[-1], ARC, "active")]))
    print(render(obj, "stroke_beam", folder,
                 [item("cube", "subtract", ARC[-1], ARC, "active")]))
    apply("sphere", "add", [(0.0, -0.3, 0.0)])
    apply("sphere", "add", ARC)
    apply("cube", "add", [(0.2, -0.28, -0.12)])
    print(render(obj, "result_add", folder))
    apply("cube", "subtract", [(-0.1, -0.29, 0.14)])
    apply("sphere", "subtract", [(0.3 * math.sin(a), -0.27, 0.3 * math.cos(a) - 0.2)
                                 for a in np.linspace(-0.7, 0.7, 24)])
    print(render(obj, "result_subtract", folder))
    print("failed:", surface.STATE["failed"] or "none")
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
