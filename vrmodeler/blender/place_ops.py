import bpy
import numpy as np
from mathutils import Matrix

from . import boolean_ops, object_ops, primitive_mesh, shape_ops, steps

LABELS = {"cube": "Cube", "uv_sphere": "UV Sphere", "ico_sphere": "Ico Sphere",
          "cylinder": "Cylinder", "cone": "Cone", "torus": "Torus", "plane": "Plane",
          "monkey": "Monkey"}
MAX_TARGETS = 8


def rotation_of(axes):
    right, forward, up = (np.asarray(axis, dtype=np.float64) for axis in axes)
    right = right / max(np.linalg.norm(right), 1e-9)
    up = up - right * np.dot(up, right)
    up = up / max(np.linalg.norm(up), 1e-9)
    forward = np.cross(up, right)
    return Matrix(np.stack([right, forward, up], axis=1).tolist())


def world_matrix(center, axes, size):
    return Matrix.Translation(tuple(center)) @ rotation_of(axes).to_4x4() @ Matrix.Scale(size, 4)


def world_shape(kind, center, axes, size):
    points, triangles = primitive_mesh.mesh(kind)
    matrix = np.array(world_matrix(center, axes, size), dtype=np.float64)
    vertices = points.astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]
    return {"vertices": vertices.tolist(), "faces": triangles.tolist(), "smooth": False}


def add(kind, center, axes, size):
    euler = rotation_of(axes).to_euler()
    if not object_ops.add_primitive(kind, center, size, rotation=tuple(euler)):
        return False, "Could not add the shape", 0
    return True, None, 1 if steps.push("Add " + LABELS[kind]) else 0


def candidates(shape):
    return [obj for obj in bpy.context.view_layer.objects
            if obj.type == "MESH" and obj.visible_get()
            and not obj.name.startswith(shape_ops.PREFIX)
            and shape_ops.overlaps(obj, shape["vertices"])]


def cut(obj, tool):
    original = obj.data
    mesh = boolean_ops.mesh_of(obj, tool, "DIFFERENCE")
    same = (len(mesh.vertices), len(mesh.polygons)) == (len(original.vertices),
                                                        len(original.polygons))
    empty = not len(mesh.polygons)
    if empty or same:
        bpy.data.meshes.remove(mesh)
        return "The result would be empty" if empty else None
    name = original.name
    obj.data = mesh
    if original.users == 0:
        bpy.data.meshes.remove(original)
    mesh.name = name
    return True


def subtract(kind, center, axes, size):
    if not primitive_mesh.closed(kind):
        return False, "A plane cannot subtract", 0
    shape = world_shape(kind, center, axes, size)
    shape_ops.sweep()
    found = candidates(shape)
    if not found:
        return False, "Nothing to subtract here", 0
    tool = shape_ops.helper(shape)
    changed, notes = 0, []
    try:
        for obj in found[:MAX_TARGETS]:
            text = boolean_ops.problem(obj, True)
            result = None if text else cut(obj, tool)
            if result is True:
                changed += 1
            elif result or text:
                notes.append(text or result)
    finally:
        mesh = tool.data
        bpy.data.objects.remove(tool, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    if not changed:
        return False, notes[0] if notes else "No change (inside or bad mesh)", 0
    return True, None, 1 if steps.push("Subtract " + LABELS[kind]) else 0


def place(kind, sign, center, axes, size):
    if kind not in object_ops.PRIMITIVES or sign not in ("add", "subtract"):
        return False, "Shape failed", 0
    if not object_ops.object_mode():
        return False, "Shapes need Object Mode", 0
    if sign == "add":
        return add(kind, center, axes, size)
    return subtract(kind, center, axes, size)
