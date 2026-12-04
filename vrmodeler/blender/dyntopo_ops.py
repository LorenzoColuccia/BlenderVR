import bpy
import numpy as np

from . import mask_ops, surface

METHODS = ("CONSTANT", "BRUSH")
UNTOUCHED = 3.0
NO_OBJECT = "No object in Sculpt Mode"
NO_KEYS = "Not with shape keys"
FAILED = "Blender could not change Dyntopo"
MIN_RESOLUTION = 1e-4
MIN_PERCENT = 0.5
MAX_PERCENT = 100.0


def paint():
    return bpy.context.scene.tool_settings.sculpt


def edge_length(settings):
    return 1.0 / max(settings.constant_detail_resolution, MIN_RESOLUTION)


def state():
    obj = mask_ops.sculpt_object()
    if obj is None:
        return None
    settings = paint()
    edge = edge_length(settings)
    method = settings.detail_type_method
    faces = mask_ops.estimate(obj, edge) if method == "CONSTANT" else None
    return {"on": mask_ops.dyntopo_on(obj), "method": method, "edge": edge,
            "percent": settings.detail_percent, "faces": faces}


def mean_edge(obj):
    mesh = obj.data
    count = len(mesh.edges)
    if not count or not len(mesh.vertices):
        return None
    pairs = np.empty(count * 2, dtype=np.int32)
    mesh.edges.foreach_get("vertices", pairs)
    points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", points)
    points = points.reshape(-1, 3)
    pairs = pairs.reshape(-1, 2)
    length = np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1).mean()
    return float(length) * mask_ops.scale_of(obj)


def prepare(obj, settings):
    if settings.detail_type_method not in METHODS:
        settings.detail_type_method = "CONSTANT"
    if abs(settings.constant_detail_resolution - UNTOUCHED) < 1e-6:
        found = mean_edge(obj)
        if found:
            settings.constant_detail_resolution = 1.0 / found


def toggle():
    obj = mask_ops.sculpt_object()
    if obj is None:
        return False, NO_OBJECT, 0
    was = mask_ops.dyntopo_on(obj)
    if not was:
        if mask_ops.multires_of(obj) is not None:
            return False, mask_ops.WITH_MULTIRES, 0
        if obj.data.shape_keys is not None:
            return False, NO_KEYS, 0
        prepare(obj, paint())
    done = mask_ops.run(bpy.ops.sculpt.dynamic_topology_toggle)
    surface.mark_changed()
    if not done or mask_ops.dyntopo_on(obj) == was:
        return False, FAILED, 0
    return True, None, 1


def set_method(name):
    if name not in METHODS or mask_ops.sculpt_object() is None:
        return False
    paint().detail_type_method = name
    return True


def set_edge(world):
    if mask_ops.sculpt_object() is None:
        return False
    paint().constant_detail_resolution = 1.0 / max(float(world), 1.0 / 1e5)
    return True


def set_percent(value):
    if mask_ops.sculpt_object() is None:
        return False
    paint().detail_percent = min(MAX_PERCENT, max(MIN_PERCENT, float(value)))
    return True
