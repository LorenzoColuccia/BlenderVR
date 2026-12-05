import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector

from render_panel import write_png
from vrmodeler.blender import edit_overlay, edit_shapes, theme

SIZE = 600


def perspective(fov, near, far):
    f = 1.0 / math.tan(fov / 2.0)
    return Matrix(((f, 0, 0, 0), (0, f, 0, 0),
                   (0, 0, (far + near) / (near - far), 2 * far * near / (near - far)),
                   (0, 0, -1, 0)))


def look_at(eye, target):
    forward = (Vector(target) - Vector(eye)).normalized()
    right = forward.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(forward)
    rot = Matrix((right, up, -forward)).to_4x4()
    return rot @ Matrix.Translation(-Vector(eye))


def main():
    folder = sys.argv[-1]
    gpu.init()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.polygons[5].select = True
    for index in obj.data.polygons[5].vertices:
        obj.data.vertices[index].select = True
    bpy.ops.object.mode_set(mode="EDIT")
    arrays = edit_overlay.mesh_arrays(obj)
    parts = edit_shapes.mesh_parts(*arrays, theme.edit_colors())
    offscreen = gpu.types.GPUOffScreen(SIZE, SIZE)
    co, tris = arrays[0], arrays[6]
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.22, 0.22, 0.22, 1.0), depth=1.0)
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_matrix(look_at((2.2, -2.6, 1.8), (0, 0, 0)))
            gpu.matrix.load_projection_matrix(perspective(0.8, 0.1, 50.0))
            gpu.state.depth_test_set("LESS_EQUAL")
            gpu.state.depth_mask_set(True)
            shader = gpu.shader.from_builtin("UNIFORM_COLOR")
            batch = batch_for_shader(shader, "TRIS", {"pos": co.astype(np.float32)},
                                     indices=tris)
            shader.uniform_float("color", (0.5, 0.5, 0.5, 1.0))
            batch.draw(shader)
            gpu.state.depth_mask_set(False)
            edit_overlay.draw_batches(edit_overlay.batches(parts), obj.matrix_world,
                                      edit_overlay.SIZE, 0.6)
            hover = {"kind": "EDGE", "points": [tuple(co[0]), tuple(co[1])]}
            edit_overlay.draw_batches(edit_overlay.batches(
                edit_shapes.hover_parts(hover, edit_overlay.HOVER_COLOR)), Matrix.Identity(4),
                edit_overlay.HOVER_SIZE, 0.6)
        buffer = fb.read_color(0, 0, SIZE, SIZE, 4, 0, "UBYTE")
    buffer.dimensions = SIZE * SIZE * 4
    path = os.path.join(folder, "edit_overlay.png")
    write_png(path, SIZE, SIZE, list(buffer))
    print(path, edit_overlay.STATE["failed"] or "shader ok")


if __name__ == "__main__":
    main()
