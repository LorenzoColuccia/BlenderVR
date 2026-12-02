import bpy
import numpy as np

from . import surface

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


def sculpt_object():
    obj = bpy.context.view_layer.objects.active
    return obj if obj is not None and obj.type == "MESH" and obj.mode == "SCULPT" else None


def scale_of(obj):
    scale = obj.matrix_world.to_scale()
    return max(1e-6, (abs(scale[0]) + abs(scale[1]) + abs(scale[2])) / 3.0)


def operator(group, name):
    return getattr(getattr(bpy.ops, group, None), name, None)


def run(op, **kwargs):
    from .brush_settings import override
    with override():
        if op is None or not op.poll():
            return False
        try:
            result = op("EXEC_DEFAULT", not bpy.app.background, **kwargs)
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


def estimate(obj, world_voxel):
    mesh = obj.data
    areas = np.empty(len(mesh.polygons), dtype=np.float32)
    mesh.polygons.foreach_get("area", areas)
    return float(areas.sum()) * scale_of(obj) ** 2 / max(world_voxel, 1e-9) ** 2


def voxel_remesh():
    obj = sculpt_object()
    if obj is None:
        return False, None
    faces = estimate(obj, voxel_size(obj))
    if faces > MAX_FACES:
        return False, f"Voxel too small: about {faces / 1e6:.1f}M faces"
    done = run(bpy.ops.object.voxel_remesh)
    surface.mark_changed()
    return done, None
