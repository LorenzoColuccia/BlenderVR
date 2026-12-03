import json

import bpy
from mathutils import Matrix, Vector

from ..core import array_spec
from . import modifier_bridge, steps

MODIFIER = "VRM Array"
KEY = "vrm_array"
PIVOT = "vrm_pivot"
NEED_MESH = "Select a mesh object"
NEED_ARRAY = "Start an array first"
NEED_OBJECT = "Array needs Object Mode"
CANNOT_APPLY = "Cannot apply: the mesh is shared or has shape keys"
PIVOT_SIZE = 0.05


def target():
    obj = modifier_bridge.active_mesh()
    return obj if obj is not None and obj.mode == "OBJECT" else None


def stored(obj):
    try:
        data = json.loads(obj.get(KEY, ""))
    except (TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def save(obj, params, size):
    obj[KEY] = json.dumps(dict(params, size=size))


def unit(index):
    return Vector([1.0 if i == index else 0.0 for i in range(3)])


def pivot_of(obj):
    mod = obj.modifiers.get(MODIFIER)
    found = mod.offset_object if mod is not None else None
    return found if found is not None and found.get(PIVOT) and found.parent == obj else None


def make_pivot(obj, size):
    for stale in [c for c in obj.children if c.get(PIVOT)]:
        discard(stale)
    pivot = bpy.data.objects.new(obj.name + " Pivot", None)
    pivot.empty_display_type = "PLAIN_AXES"
    pivot.empty_display_size = size * PIVOT_SIZE
    pivot[PIVOT] = True
    pivot.parent = obj
    pivot.hide_select = True
    for collection in obj.users_collection:
        collection.objects.link(pivot)
    layer = bpy.context.view_layer
    layer.update()
    if pivot.name in layer.objects:
        pivot.hide_set(True)
    return pivot


def drop_pivot(obj):
    pivot = pivot_of(obj)
    mod = obj.modifiers.get(MODIFIER)
    if mod is not None:
        mod.offset_object = None
    discard(pivot)


def discard(pivot):
    if pivot is not None:
        bpy.data.objects.remove(pivot, do_unlink=True)


def ring(obj, params):
    sign = params["sign"]
    side = (params["axis"] + 1) % 3
    scale = max(abs(obj.matrix_world.to_scale()[side]), 1e-6)
    centre = unit(side) * (-sign * params["radius"] / scale)
    turn = Matrix.Rotation(sign * array_spec.step(params["count"], params["angle"]), 4,
                           unit(params["axis"]))
    return Matrix.Translation(centre) @ turn @ Matrix.Translation(-centre)


def configure(obj, mod, params, size):
    mod.fit_type = "FIXED_COUNT"
    mod.count = params["count"]
    linear = params["mode"] == array_spec.LINEAR
    mod.use_relative_offset = linear
    mod.use_constant_offset = False
    mod.use_object_offset = not linear
    if linear:
        mod.relative_offset_displace = unit(params["axis"]) * (params["spacing"] * params["sign"])
        drop_pivot(obj)
        return
    pivot = pivot_of(obj) or make_pivot(obj, size)
    mod.offset_object = pivot
    pivot.matrix_basis = ring(obj, params)


def current(obj):
    data = stored(obj)
    if data is None or obj.modifiers.get(MODIFIER) is None:
        return None, 1.0
    size = data.get("size") if isinstance(data.get("size"), (int, float)) else 1.0
    return array_spec.clean(data, size), size


def state():
    obj = modifier_bridge.active_mesh()
    params, size = current(obj) if obj is not None else (None, 1.0)
    return None if params is None else dict(params, size=size)


def world_size(obj):
    return max(max(obj.dimensions), 1e-3)


def start(mode):
    obj = target()
    if obj is None:
        return False, NEED_OBJECT if modifier_bridge.active_mesh() is not None else NEED_MESH
    params, size = current(obj)
    if params is None:
        size = world_size(obj)
        params = array_spec.clean({}, size)
    if params["mode"] != mode:
        params["axis"] = 2 if mode == array_spec.CIRCULAR else 0
    params["mode"] = mode
    if mode == array_spec.CIRCULAR and params["radius"] <= 0.0:
        params["radius"] = array_spec.default_radius(size, params["count"])
    mod = obj.modifiers.get(MODIFIER) or obj.modifiers.new(MODIFIER, "ARRAY")
    configure(obj, mod, params, size)
    save(obj, params, size)
    return True, "Array {}: {} copies".format(dict(array_spec.MODES)[mode], params["count"])


def set_value(prop, value):
    obj = target()
    if obj is None:
        return False, None
    params, size = current(obj)
    if params is None:
        return False, NEED_ARRAY
    params[prop] = value
    params = array_spec.clean(params, size)
    configure(obj, obj.modifiers[MODIFIER], params, size)
    save(obj, params, size)
    return True, None


def remove():
    obj = target()
    if obj is None:
        return False, None
    params, _ = current(obj)
    if params is None:
        return False, NEED_ARRAY
    drop_pivot(obj)
    obj.modifiers.remove(obj.modifiers[MODIFIER])
    del obj[KEY]
    return True, "Array removed"


def apply():
    obj = target()
    if obj is None:
        return False, None
    params, _ = current(obj)
    if params is None:
        return False, NEED_ARRAY
    pivot = pivot_of(obj)
    with bpy.context.temp_override(object=obj, active_object=obj):
        done = steps.call(bpy.ops.object.modifier_apply, modifier=MODIFIER)
    if not done:
        return False, CANNOT_APPLY
    discard(pivot)
    del obj[KEY]
    return True, "Array applied"


def discard_orphans():
    for obj in [o for o in bpy.data.objects if o.get(PIVOT) and o.parent is None]:
        bpy.data.objects.remove(obj, do_unlink=True)


def hidden(obj):
    return bool(obj.get(PIVOT))


__all__ = ["apply", "discard_orphans", "hidden", "remove", "set_value", "start", "state"]
