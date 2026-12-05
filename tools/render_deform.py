import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import bpy
import gpu
import numpy as np
from mathutils import Vector
from render_cut import BACKGROUND, EYE, HEIGHT, WIDTH
from render_panel import write_png
from render_ring import draw_scene, look_at, make_sphere, perspective

from vrmodeler.blender import blade_draw, draw
from vrmodeler.core import deform_lines, mathx

TILT = mathx.q_from_axis_angle(mathx.normalize((1.0, 0.6, 0.3)), 0.9)
AXES = {"ready": deform_lines.AXES, "miss": deform_lines.AXES,
        "active": tuple(mathx.q_rotate(TILT, axis) for axis in deform_lines.AXES)}
BALLS = (("ready", (-0.35, -0.1, 0.45), 0.22), ("miss", (0.55, -0.1, 0.55), 0.15),
         ("active", (0.3, -0.1, 0.0), 0.18))


def view(states):
    spheres = [{"side": "right", "center": center, "radius": radius, "state": state, "count": 1,
                "axes": AXES[state]} for state, center, radius in BALLS if state in states]
    return {"sculpt_target": None, "blades": [], "brushes": [], "spheres": spheres,
            "shapes": [], "knives": [], "held": {}, "ray": {}, "near": {}, "boxes": [],
            "frame": None}


def pixels(obj, data):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=BACKGROUND, depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.2))))
            draw_scene(obj)
            blade_draw.draw(data)
            shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            viewport = gpu.state.viewport_get()
            for item in data["spheres"]:
                draw.stroke(shader, viewport, deform_lines.COLORS[item["state"]],
                            deform_lines.lines(item), True, 3.0)
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(buffer, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    obj = make_sphere()
    for name, states in (("all", ("ready", "miss", "active")), ("ready", ("ready",))):
        path = os.path.join(folder, f"deform_{name}.png")
        write_png(path, WIDTH, HEIGHT, pixels(obj, view(states)).reshape(-1).tolist())
        print(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
