import math

import bmesh
from bl import bpy

from vrmodeler.blender.brush_settings import override
from vrmodeler.core import shapes

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
RADIUS = 0.1
BALL = 4.0 / 3.0 * math.pi * RADIUS ** 3


def volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    result = bm.calc_volume(signed=True)
    bm.free()
    return result


def sculpt_target(subdivisions=5):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=0.5)
    obj = bpy.context.active_object
    obj.name = "Clay"
    bpy.ops.ed.undo_push(message="init")
    bpy.ops.object.mode_set(mode="SCULPT")
    bpy.ops.ed.undo_push(message="sculpt")
    return obj


def bare_target(subdivisions=5):
    obj = sculpt_target(subdivisions)
    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    return obj


def stamp(kind, center, radius=RADIUS):
    return shapes.build(kind, [center], RIGHT, UP, radius)


def counts(obj):
    return (len(obj.data.vertices), len(obj.data.polygons))


def undoable(op, undo=True, **kwargs):
    with override():
        return "FINISHED" in op("EXEC_DEFAULT", bool(undo), **kwargs)
