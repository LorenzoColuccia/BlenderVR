import bpy

from ..core import mirror_planes
from . import theme

MIRROR = ("use_mirror_x", "use_mirror_y", "use_mirror_z")


def target(name):
    obj = bpy.data.objects.get(name) if name else None
    return obj if obj is not None and obj.type == "MESH" else None


def axes_of(obj):
    rotation = obj.matrix_world.to_3x3().normalized()
    return tuple(tuple(float(rotation[row][column]) for row in range(3)) for column in range(3))


def frame(name):
    obj = target(name)
    if obj is None:
        return None
    return {"origin": tuple(float(v) for v in obj.matrix_world.translation),
            "axes": axes_of(obj), "size": mirror_planes.size_of(obj.dimensions),
            "on": tuple(bool(getattr(obj.data, key)) for key in MIRROR),
            "colors": theme.axis_colors()}
