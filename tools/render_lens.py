import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import bpy
import gpu
import numpy as np
from mathutils import Vector
from render_panel import write_png
from render_ring import draw_scene, look_at, perspective

from vrmodeler.blender import lens

WIDTH = 900
HEIGHT = 700
EYE = Vector((0.0, -0.9, 0.25))
SPHERE = 0.3
TIP = (0.0, -0.3, 0.0)
BRUSH = 0.04
BACKGROUND = (0.08, 0.08, 0.1, 1.0)


def make_mesh(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if kind == "quads":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=SPHERE, segments=96, ring_count=48)
    else:
        bpy.ops.mesh.primitive_ico_sphere_add(radius=SPHERE, subdivisions=5)
    obj = bpy.context.active_object
    obj.name = "Head"
    bpy.ops.object.mode_set(mode="SCULPT")
    return obj


def brush(center=TIP, radius=BRUSH, state="ready"):
    return {"side": "right", "center": center, "radius": radius, "state": state,
            "normal": (0.0, -1.0, 0.0)}


def screen(point, eye=None):
    projection = perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0)
    clip = projection @ look_at(eye or EYE, Vector((0.0, 0.0, 0.0))) @ Vector((*point, 1.0))
    return (clip.x / clip.w * 0.5 + 0.5) * WIDTH, (clip.y / clip.w * 0.5 + 0.5) * HEIGHT


def pixels(obj, view, draw_lens=True):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=BACKGROUND, depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            draw_scene(obj)
            if draw_lens:
                lens.draw(view, "XR")
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return np.array(buffer, dtype=np.uint8).reshape(HEIGHT, WIDTH, 4)


def render(obj, name, folder, view):
    image = pixels(obj, view)
    path = os.path.join(folder, f"lens_{name}.png")
    write_png(path, WIDTH, HEIGHT, image.reshape(-1).tolist())
    return path


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    for kind in ("triangles", "quads"):
        obj = make_mesh(kind)
        for size in ("small", "medium", "large"):
            lens.forget()
            view = {"sculpt_target": obj.name, "lens": size, "brushes": [brush()]}
            print(render(obj, f"{kind}_{size}", folder, view))
        lens.forget()
        far = brush((0.15, -0.26, 0.05), 0.02, "active")
        view = {"sculpt_target": obj.name, "lens": "large", "brushes": [far]}
        print(render(obj, f"{kind}_active", folder, view))
    print("failed:", lens.STATE["failed"] or "none")


if __name__ == "__main__":
    main()
