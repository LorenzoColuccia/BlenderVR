import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import gpu
import numpy as np
from mathutils import Vector
from render_panel import write_png
from render_ring import draw_scene, look_at, make_sphere, perspective

from vrmodeler.blender import blade_draw, surface
from vrmodeler.core import blade

WIDTH = 900
HEIGHT = 700
EYE = Vector((0.45, -0.85, 0.3))
BACKGROUND = (0.08, 0.08, 0.1, 1.0)


def shape(state, origin=(0.0, 0.0, 0.0), normal=(1.0, 0.0, 0.0)):
    return {"side": "right", "state": state, "origin": origin, "forward": (0.0, -1.0, 0.0),
            "up": (0.0, 0.0, 1.0), "normal": normal, "length": blade.LENGTH,
            "half_height": blade.HALF_HEIGHT, "scale": 1.0}


def pixels(obj, view, sheet=True, band=True, body=True):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=BACKGROUND, depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            if body:
                draw_scene(obj)
            if band:
                surface.draw(view, "XR")
            if sheet:
                blade_draw.draw(view)
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(buffer, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def render(obj, name, folder, view):
    path = os.path.join(folder, f"cut_{name}.png")
    write_png(path, WIDTH, HEIGHT, pixels(obj, view).reshape(-1).tolist())
    return path


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    obj = make_sphere()
    for state in ("ready", "armed"):
        view = {"sculpt_target": obj.name, "blades": [shape(state, (0.05, 0.0, 0.0))],
                "brushes": []}
        print(render(obj, state, folder, view))
    global EYE
    EYE = Vector((1.3, -0.25, 0.15))
    view = {"sculpt_target": obj.name, "blades": [shape("ready", (0.05, 0.0, 0.0))], "brushes": []}
    print(render(obj, "front", folder, view))
    print("failed:", surface.STATE["failed"] or "none")


if __name__ == "__main__":
    main()
