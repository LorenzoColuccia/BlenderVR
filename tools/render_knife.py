import math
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

from vrmodeler.blender import blade_draw
from vrmodeler.core import knife_lines, mathx


def curve(count=40, closed=False):
    if closed:
        return [(0.2 * math.cos(2.0 * math.pi * i / count), -0.6, 0.2 * math.sin(2.0 * math.pi * i / count))
                for i in range(count + 1)]
    return [(-0.55 + 1.1 * i / count, -0.6, 0.12 * math.sin(math.pi * i / count) - 0.1)
            for i in range(count + 1)]


def item(points, state):
    found = knife_lines.beam(points, (0.0, 1.0, 0.0), 1.0)
    return dict({"side": "right", "state": state, "tip": points[-1], "right": (1.0, 0.0, 0.0),
                 "up": (0.0, 0.0, 1.0), "scale": 1.0}, **found)


def pixels(obj, view):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=BACKGROUND, depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            draw_scene(obj)
            blade_draw.draw(view)
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(buffer, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    obj = make_sphere()
    for name, points in (("open", curve()), ("closed", curve(closed=True))):
        view = {"sculpt_target": obj.name, "blades": [], "brushes": [],
                "knives": [item(points, "active")]}
        path = os.path.join(folder, f"knife_{name}.png")
        write_png(path, WIDTH, HEIGHT, pixels(obj, view).reshape(-1).tolist())
        print(path, mathx.length(view["knives"][0]["normal"]))
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
