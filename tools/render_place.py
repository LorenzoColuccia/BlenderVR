import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import bpy
import gpu
import numpy as np
from mathutils import Vector
from render_panel import write_png
from render_ring import draw_scene, look_at, make_sphere, perspective

from vrmodeler.blender import blade_draw
from vrmodeler.blender.primitive_mesh import CACHE

WIDTH = 900
HEIGHT = 700
EYE = Vector((0.9, -1.1, 0.7))
BACKGROUND = (0.08, 0.08, 0.1, 1.0)
AXES = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
TURNED = ((0.8, 0.6, 0.0), (-0.6, 0.8, 0.0), (0.0, 0.0, 1.0))
KINDS = ("cube", "uv_sphere", "ico_sphere", "cylinder", "cone", "torus", "plane", "monkey")


def item(kind, sign, state="ready", center=(0.3, -0.2, 0.15), axes=TURNED, size=0.3):
    return {"side": "right", "kind": kind, "sign": sign, "center": center, "axes": axes,
            "size": size, "state": state}


def pixels(obj, items):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=BACKGROUND, depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            draw_scene(obj)
            blade_draw.draw({"places": items})
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(buffer, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    print("Blender", bpy.app.version_string, len(CACHE))
    obj = make_sphere()
    cases = {"add": [item("cube", "add")], "subtract": [item("cube", "subtract")],
             "placed": [item("cube", "add", "placed")]}
    for kind in KINDS:
        cases[kind] = [item(kind, "subtract", center=(0.25, -0.3, 0.1))]
    for name, items in cases.items():
        path = os.path.join(folder, f"place_{name}.png")
        write_png(path, WIDTH, HEIGHT, pixels(obj, items).reshape(-1).tolist())
        print(path)


if __name__ == "__main__":
    main()
