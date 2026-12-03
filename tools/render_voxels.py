import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import bpy
import gpu
from mathutils import Vector
from render_panel import write_png
from render_ring import (
    EYE,
    HEIGHT,
    WIDTH,
    draw_scene,
    look_at,
    make_sphere,
    perspective,
)

from vrmodeler.blender import draw, surface

SIZES = {"5mm": 0.005, "1cm": 0.01, "3cm": 0.03}
FRONT = (0.0, -0.3, 0.0)


def grid(size):
    return {"center": FRONT, "origin": (0.0, 0.0, 0.0),
            "cell": ((size, 0.0, 0.0), (0.0, size, 0.0), (0.0, 0.0, size))}


def render(obj, name, folder, size):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    view = {"sculpt_target": obj.name, "brushes": [], "voxel": grid(size)}
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.08, 0.08, 0.1, 1.0), depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            draw_scene(obj)
            draw.draw_voxels(view)
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    path = os.path.join(folder, f"voxels_{name}.png")
    write_png(path, WIDTH, HEIGHT, list(buffer))
    return path


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    obj = make_sphere()
    for name, size in SIZES.items():
        print(render(obj, name, folder, size))
    print("failed:", surface.STATE["failed"] or "none")
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
