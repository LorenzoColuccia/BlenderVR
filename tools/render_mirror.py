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

from vrmodeler.blender import blade_draw, draw, theme
from vrmodeler.core import mirror_planes

WIDTH = 900
HEIGHT = 700
EYE = Vector((0.9, -1.1, 0.7))
BACKGROUND = (0.08, 0.08, 0.1, 1.0)
CASES = {"x": (True, False, False), "xz": (True, False, True), "none": (False, False, False),
         "all": (True, True, True)}
MODES = {"axes_only": {"fixed": True, "halo": False}, "halo_only": {"fixed": False, "halo": True},
         "both_off": {"fixed": False, "halo": False}}


def item(on, size=0.5, fixed=True, halo=True):
    return {"origin": (0.0, 0.0, 0.0), "axes": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
            "size": size, "on": on, "colors": theme.axis_colors(), "fixed": fixed, "halo": halo}


def pixels(obj, on, body=True, planes=True, lines=True, fixed=True, halo=True):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    view = {"mirror_planes": [item(on, fixed=fixed, halo=halo)]}
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=BACKGROUND, depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            if body:
                draw_scene(obj)
            if planes:
                blade_draw.draw(view)
            if lines:
                shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
                viewport = gpu.state.viewport_get()
                for color, coords, depth in mirror_planes.segments(view["mirror_planes"][0]):
                    draw.stroke(shader, viewport, color, coords, depth, draw.LINE_WIDTH)
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(buffer, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    print("Blender", bpy.app.version_string)
    obj = make_sphere()
    for name, on in CASES.items():
        path = os.path.join(folder, f"mirror_{name}.png")
        write_png(path, WIDTH, HEIGHT, pixels(obj, on).reshape(-1).tolist())
        print(path)
    for name, kinds in MODES.items():
        path = os.path.join(folder, f"mirror_xz_{name}.png")
        write_png(path, WIDTH, HEIGHT, pixels(obj, CASES["xz"], **kinds).reshape(-1).tolist())
        print(path)


if __name__ == "__main__":
    main()
