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

from vrmodeler.blender import blade_draw, clay_carve, clay_volume, shape_ops, surface
from vrmodeler.core import mathx, shapes
from vrmodeler.core.inputs import Frame, Hand

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
RADIUS = 0.06
LIGHT = np.array([-0.4, -0.7, 0.6])
CUT = [(0.2 * math.sin(a), -0.285 * math.cos(a), 0.05 * math.sin(2.0 * a)) for a in np.linspace(-0.9, 0.9, 30)]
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


def pixels(obj, items=(), frame=None, eye=EYE, extra=None):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.08, 0.08, 0.1, 1.0), depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(eye, Vector((0.0, 0.0, 0.0))))
            if obj is not None:
                draw_mesh(obj)
            blade_draw.draw({"shapes": list(items), "frame": frame, **(extra or {})})
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(list(buffer), dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def render(obj, name, folder, items=(), frame=None, eye=EYE, extra=None):
    found = pixels(obj, items, frame, eye, extra)
    path = os.path.join(folder, f"clay_{name}.png")
    write_png(path, WIDTH, HEIGHT, list(found.reshape(-1)))
    return path


CLOSE = Vector((0.0, -0.32, 0.16))


def hands(left=None, right=None):
    turn = mathx.q_from_axis_angle((1.0, 0.0, 0.0), 2.2)
    return Frame(left=Hand(grip=((-0.06, 0.0, 0.0), turn), active=True, **(left or {})),
                 right=Hand(grip=((0.06, 0.0, 0.0), turn), active=True, **(right or {})))


def grown(kind, points, radius=RADIUS):
    volume = clay_volume.ClayVolume(kind, radius, RIGHT, UP)
    for point in points:
        volume.grow(point)
    volume.settle()
    return volume


def carved(obj, kind, points, radius=RADIUS, spin=0.0):
    cutter = clay_carve.CarvedVolume(kind, radius, RIGHT, UP, obj)
    for i, point in enumerate(points):
        cutter.grow(point, (math.cos(spin * i), 0.0, -math.sin(spin * i)), UP)
    return cutter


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
    ball = grown("sphere", ARC)
    print(render(obj, "volume_ball", folder, [item("sphere", "add", ARC[-1], (), "active")],
                 extra={"volumes": [ball]}))
    box = grown("cube", ARC[:18], 0.045)
    print(render(obj, "volume_cube", folder, [item("cube", "add", ARC[17], (), "active")],
                 extra={"volumes": [box]}))
    cutter = carved(obj, "sphere", CUT)
    print(render(obj, "carve_ball", folder, [item("sphere", "subtract", CUT[-1])]))
    cutter.release()
    cutter = carved(obj, "cube", CUT[:20], 0.045, 0.12)
    print(render(obj, "carve_cube", folder, [item("cube", "subtract", CUT[19])]))
    cutter.release()
    print(render(None, "controllers_idle", folder, frame=hands(), eye=CLOSE))
    print(render(None, "controllers_pressed", folder, eye=CLOSE,
                 frame=hands({"a": 1.0, "stick": (0.9, 0.3)}, {"b": 1.0, "stick_click": 1.0})))
    apply("sphere", "add", [(0.0, -0.3, 0.0)])
    apply("sphere", "add", ARC)
    apply("cube", "add", [(0.2, -0.28, -0.12)])
    print(render(obj, "result_add", folder))
    apply("cube", "subtract", [(-0.1, -0.29, 0.14)])
    print(render(obj, "result_cut", folder))
    apply("sphere", "subtract", [(0.3 * math.sin(a), -0.27, 0.3 * math.cos(a) - 0.2)
                                 for a in np.linspace(-0.7, 0.7, 24)])
    print(render(obj, "result_subtract", folder))
    print("failed:", surface.STATE["failed"] or "none")
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
