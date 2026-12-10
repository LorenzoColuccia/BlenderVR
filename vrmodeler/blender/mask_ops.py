import time

import bpy
from mathutils import Vector

from . import meshdata, surface

OPS = {
    "clear": ("paint", "mask_flood_fill", {"mode": "VALUE", "value": 0.0}),
    "fill": ("paint", "mask_flood_fill", {"mode": "VALUE", "value": 1.0}),
    "invert": ("paint", "mask_flood_fill", {"mode": "INVERT"}),
    "smooth": ("sculpt", "mask_filter", {"filter_type": "SMOOTH"}),
    "sharpen": ("sculpt", "mask_filter", {"filter_type": "SHARPEN"}),
    "grow": ("sculpt", "mask_filter", {"filter_type": "GROW"}),
    "shrink": ("sculpt", "mask_filter", {"filter_type": "SHRINK"}),
    "contrast_up": ("sculpt", "mask_filter", {"filter_type": "CONTRAST_INCREASE"}),
    "contrast_down": ("sculpt", "mask_filter", {"filter_type": "CONTRAST_DECREASE"}),
    "extract": ("sculpt", "paint_mask_extract", {}),
    "slice": ("sculpt", "paint_mask_slice", {}),
}
MAX_FACES = 2_000_000
WITH_MULTIRES = "Not with Multires levels"
WITH_DYNTOPO = "Turn off Dyntopo first"
MEASURE_PAUSE = 1.0
MEASURE = {"key": None, "value": 0.0, "triangles": None, "time": 0.0}


def sculpt_object():
    obj = bpy.context.view_layer.objects.active
    return obj if obj is not None and obj.type == "MESH" and obj.mode == "SCULPT" else None


def multires_of(obj):
    return next((item for item in obj.modifiers if item.type == "MULTIRES"), None)


def dyntopo_on(obj):
    return bool(obj.use_dynamic_topology_sculpting)


def not_flat(obj):
    if multires_of(obj) is not None:
        return WITH_MULTIRES
    return WITH_DYNTOPO if dyntopo_on(obj) else None


def scale_of(obj):
    scale = obj.matrix_world.to_scale()
    return max(1e-6, (abs(scale[0]) + abs(scale[1]) + abs(scale[2])) / 3.0)


def operator(group, name):
    return getattr(getattr(bpy.ops, group, None), name, None)


def run(op, undo=True, **kwargs):
    from .brush_settings import override
    with override():
        if op is None or not op.poll():
            return False
        try:
            result = op("EXEC_DEFAULT", undo and not bpy.app.background, **kwargs)
        except (RuntimeError, TypeError):
            return False
    return "FINISHED" in result


def mask_op(name):
    if sculpt_object() is None or name not in OPS:
        return False
    group, op_name, kwargs = OPS[name]
    done = run(operator(group, op_name), **kwargs)
    surface.mark_changed()
    return done


def voxel_size(obj):
    return obj.data.remesh_voxel_size * scale_of(obj)


def set_voxel(world):
    obj = sculpt_object()
    if obj is not None:
        obj.data.remesh_voxel_size = max(1e-5, float(world) / scale_of(obj))


def surface_measure(obj):
    mesh = obj.data
    shape = (obj.name, len(mesh.vertices), len(mesh.polygons))
    key = shape + (surface.STATE["version"],)
    if MEASURE["key"] == key:
        return MEASURE["value"]
    now = time.monotonic()
    same = MEASURE["key"] is not None and MEASURE["key"][:3] == shape
    if same and now - MEASURE["time"] < MEASURE_PAUSE:
        return MEASURE["value"]
    positions, triangles = meshdata.geometry(obj, MEASURE["triangles"] if same else None)
    MEASURE.update(key=key, value=meshdata.projected_area(positions, triangles),
                   triangles=triangles, time=now)
    return MEASURE["value"]


def forget():
    MEASURE.update(key=None, triangles=None, value=0.0)


def estimate(obj, world_voxel):
    return surface_measure(obj) * scale_of(obj) ** 2 / max(world_voxel, 1e-9) ** 2


def voxel_grid(obj):
    matrix = obj.matrix_world
    rotation = matrix.to_3x3()
    cell = obj.data.remesh_voxel_size
    edges = tuple(tuple(rotation @ Vector(axis) * cell)
                  for axis in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
    corners = [matrix @ Vector(corner) for corner in obj.bound_box]
    center = sum(corners, Vector()) / len(corners)
    return {"cell": edges, "origin": tuple(matrix.translation), "center": tuple(center)}


def voxel_remesh(limit=MAX_FACES):
    obj = sculpt_object()
    if obj is None:
        return False, None
    flat = not_flat(obj)
    if flat is not None:
        return False, flat
    faces = estimate(obj, voxel_size(obj))
    if faces > limit:
        return False, f"Voxel too small: about {faces / 1e6:.1f}M faces"
    done = run(bpy.ops.object.voxel_remesh)
    surface.mark_changed()
    return done, None
