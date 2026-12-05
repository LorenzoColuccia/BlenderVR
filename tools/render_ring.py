import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))

import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector
from render_panel import write_png

from vrmodeler.blender import blade_draw, surface
from vrmodeler.core import ring_spec

WIDTH = 900
HEIGHT = 700
EYE = Vector((0.0, -0.9, 0.25))
SPHERE = 0.3
CASES = {
    "ready": {"center": (0.0, -0.3, 0.0), "radius": 0.12, "state": "ready"},
    "active": {"center": (0.0, -0.27, 0.0), "radius": 0.12, "state": "active"},
    "wide": {"center": (0.1, -0.28, 0.05), "radius": 0.2, "state": "ready"},
    "small": {"center": (-0.12, -0.27, -0.08), "radius": 0.03, "state": "ready"},
    "add": {"center": (0.0, -0.3, 0.0), "radius": 0.12, "state": "ready", "sign": "add",
            "strength": 1.0},
    "add_weak": {"center": (0.0, -0.3, 0.0), "radius": 0.12, "state": "ready", "sign": "add",
                 "strength": 0.15},
    "subtract": {"center": (0.0, -0.3, 0.0), "radius": 0.12, "state": "ready", "sign": "subtract",
                 "strength": 0.6},
    "subtract_active": {"center": (0.0, -0.27, 0.0), "radius": 0.12, "state": "active",
                        "sign": "subtract", "strength": 1.0},
    "add_side": {"center": (0.12, -0.28, 0.05), "radius": 0.1, "state": "ready", "sign": "add",
                 "strength": 0.8},
    "float": {"center": (0.0, -0.4, 0.0), "radius": 0.15, "state": "ready", "sign": "add",
              "strength": 1.0},
    "add_wide": {"center": (0.1, -0.28, 0.05), "radius": 0.2, "state": "ready", "sign": "add",
                 "strength": 0.5},
    "add_half": {"center": (0.0, -0.3, 0.0), "radius": 0.12, "state": "ready", "sign": "add",
                 "strength": 0.5},
    "add_active": {"center": (0.0, -0.3, 0.0), "radius": 0.12, "state": "active", "sign": "add",
                   "strength": 1.0},
}


MIRRORS = {"x": (True, False, False), "xz": (True, False, True)}


def axes_frame(on):
    return {"origin": (0.0, 0.0, 0.0), "axes": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                                                (0.0, 0.0, 1.0)), "size": 0.5, "on": on}


def perspective(fov, aspect, near, far):
    scale = 1.0 / math.tan(math.radians(fov) / 2.0)
    return Matrix(((scale / aspect, 0.0, 0.0, 0.0), (0.0, scale, 0.0, 0.0),
                   (0.0, 0.0, (far + near) / (near - far), 2.0 * far * near / (near - far)),
                   (0.0, 0.0, -1.0, 0.0)))


def look_at(eye, target):
    forward = (target - eye).normalized()
    right = forward.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(forward)
    rotation = Matrix((right, up, -forward)).to_4x4()
    return rotation @ Matrix.Translation(-eye)


def make_sphere():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=SPHERE, subdivisions=5)
    obj = bpy.context.active_object
    obj.name = "Head"
    bpy.ops.object.mode_set(mode="SCULPT")
    return obj


def draw_scene(obj, scale=1.0):
    positions, _, triangles = surface.mesh_arrays(obj)
    normals = positions / np.linalg.norm(positions, axis=1, keepdims=True)
    positions = positions * np.float32(scale)
    light = np.array([-0.4, -0.7, 0.6], dtype=np.float32)
    shade = 0.25 + 0.6 * np.clip(normals @ light / np.linalg.norm(light), 0.0, 1.0)
    colors = np.repeat(shade[:, None], 3, axis=1)
    colors = np.concatenate([colors, np.ones((len(colors), 1))], axis=1).astype(np.float32)
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": positions, "color": colors},
                             indices=triangles)
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    shader.bind()
    batch.draw(shader)


def blade(state):
    return {"side": "right", "state": state, "origin": (0.1, 0.0, 0.0), "normal": (1.0, 0.0, 0.0),
            "scale": 1.0}


def ball_of(brush):
    return [{"side": "right", "center": brush["center"], "radius": brush["radius"],
             "rgb": ring_spec.PALETTES[ring_spec.kind(brush)]["ready"]}] if brush else []


def pixels(obj, brush, cut=None, mirror=None, raised=0.0, ball=False):
    offscreen = gpu.types.GPUOffScreen(WIDTH, HEIGHT)
    view = {"sculpt_target": obj.name, "blades": [blade(cut)] if cut else [],
            "brushes": [dict(brush, side="right", normal=(0.0, -1.0, 0.0))] if brush else [],
            "mirror": mirror, "balls": ball_of(brush) if ball else []}
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.08, 0.08, 0.1, 1.0), depth=1.0)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_projection_matrix(perspective(45.0, WIDTH / HEIGHT, 0.05, 10.0))
            gpu.matrix.load_matrix(look_at(EYE, Vector((0.0, 0.0, 0.0))))
            draw_scene(obj, 1.0 + raised)
            surface.draw(view, "XR")
            blade_draw.draw({"balls": view["balls"]})
        buffer = fb.read_color(0, 0, WIDTH, HEIGHT, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = WIDTH * HEIGHT * 4
    return buffer


def render(obj, name, folder, brush, cut=None, mirror=None, raised=0.0, ball=False):
    path = os.path.join(folder, f"ring_{name}.png")
    write_png(path, WIDTH, HEIGHT, list(pixels(obj, brush, cut, mirror, raised, ball)))
    return path


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    obj = make_sphere()
    for name, brush in CASES.items():
        print(render(obj, name, folder, brush))
    for name, on in MIRRORS.items():
        print(render(obj, "mirror_" + name, folder, CASES["add_side"], mirror=axes_frame(on)))
    for name in ("add", "add_active"):
        print(render(obj, name + "_buried", folder, CASES[name], raised=0.06))
    print(render(obj, "float_ball", folder, CASES["float"], ball=True))
    print(render(obj, "cut_ready", folder, None, "ready"))
    print(render(obj, "cut_armed", folder, CASES["ready"], "armed"))
    print("failed:", surface.STATE["failed"] or "none", "| ring:", surface.RING["failed"] or "none")


if __name__ == "__main__":
    main()
