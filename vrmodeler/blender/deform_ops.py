import bpy
import numpy as np
from mathutils import Vector

from . import mask_ops, steps, surface

MIRROR = ("use_mirror_x", "use_mirror_y", "use_mirror_z")
MASK = ".sculpt_mask"
HIDDEN = ".hide_vert"
MAX_VERTICES = 2000000
MIN_WEIGHT = 1e-3
NEED_KEYS = "Deform needs a mesh without shape keys"
TOO_HEAVY = "The mesh is too heavy for Deform"
ALL_MASKED = "Everything inside the sphere is masked or hidden"
STATE = {"stroke": None, "why": None}


def read(mesh, name, field, dtype, width):
    attribute = mesh.attributes.get(name)
    count = len(mesh.vertices)
    if attribute is None or attribute.domain != "POINT" or len(attribute.data) != count:
        return None
    found = np.empty(count * width, dtype=dtype)
    attribute.data.foreach_get(field, found)
    return found.reshape(-1, width) if width > 1 else found


def points_of(mesh):
    return read(mesh, "position", "vector", np.float32, 3)


def usable(obj):
    mesh = obj.data
    return len(mesh.vertices) <= MAX_VERTICES and mesh.shape_keys is None


def refusal(obj):
    if obj.data.shape_keys is not None:
        return NEED_KEYS
    return TOO_HEAVY if len(obj.data.vertices) > MAX_VERTICES else None


def sphere(obj, center, radius):
    inverse = obj.matrix_world.inverted_safe()
    return np.array(inverse @ Vector(center), dtype=np.float32), radius / mask_ops.scale_of(obj)


def mirror_signs(obj):
    axes = [i for i, name in enumerate(MIRROR) if getattr(obj.data, name, False)]
    signs = []
    for mask in range(1 << len(axes)):
        sign = np.ones(3, dtype=np.float32)
        for bit, axis in enumerate(axes):
            if mask >> bit & 1:
                sign[axis] = -1.0
        signs.append(sign)
    return signs


def inside(points, center, radius):
    near = np.nonzero(np.all(np.abs(points - center) <= radius, axis=1))[0]
    distance = np.linalg.norm(points[near] - center, axis=1)
    keep = distance < radius
    return near[keep], distance[keep]


def falloff(distance, radius):
    free = 1.0 - np.clip(distance / radius, 0.0, 1.0)
    return free * free * (3.0 - 2.0 * free)


def probe(center, radius):
    obj = mask_ops.sculpt_object()
    if obj is None or not usable(obj):
        return 0
    points = points_of(obj.data)
    local, size = sphere(obj, center, radius)
    found = [inside(points, local * sign, size)[0] for sign in mirror_signs(obj)]
    return len(np.unique(np.concatenate(found))) if found else 0


def capture(obj, points, center, radius, strength):
    local, size = sphere(obj, center, radius)
    mask = read(obj.data, MASK, "value", np.float32, 1)
    hidden = read(obj.data, HIDDEN, "value", bool, 1)
    parts = []
    for sign in mirror_signs(obj):
        index, distance = inside(points, local * sign, size)
        weight = strength * falloff(distance, size)
        if mask is not None:
            weight = weight * (1.0 - mask[index])
        if hidden is not None:
            weight = np.where(hidden[index], 0.0, weight)
        keep = weight > MIN_WEIGHT
        if keep.any():
            parts.append((index[keep], weight[keep].astype(np.float32), sign))
    return parts


def why():
    return STATE["why"]


def begin(center, radius, strength):
    STATE["why"] = None
    obj = mask_ops.sculpt_object()
    if obj is None:
        return 0
    if not usable(obj):
        STATE["why"] = refusal(obj)
        return 0
    points = points_of(obj.data)
    parts = capture(obj, points, center, radius, strength)
    if not parts:
        local, size = sphere(obj, center, radius)
        if len(inside(points, local, size)[0]):
            STATE["why"] = ALL_MASKED
        return 0
    union = np.unique(np.concatenate([index for index, _, _ in parts]))
    where = [np.searchsorted(union, index) for index, _, _ in parts]
    linear = np.array(obj.matrix_world.to_3x3().inverted_safe(), dtype=np.float32)
    STATE["stroke"] = {"name": obj.name, "points": points, "union": union, "base": points[union],
                       "parts": [(w, weight, sign) for w, (_, weight, sign) in zip(where, parts)],
                       "start": np.array(center, dtype=np.float32), "linear": linear, "moved": False}
    return len(union)


def move(center):
    stroke = STATE["stroke"]
    obj = bpy.data.objects.get(stroke["name"]) if stroke else None
    if obj is None or obj.mode != "SCULPT":
        return False
    delta = stroke["linear"] @ (np.array(center, dtype=np.float32) - stroke["start"])
    shift = np.zeros_like(stroke["base"])
    for where, weight, sign in stroke["parts"]:
        shift[where] += weight[:, None] * (delta * sign)
    stroke["points"][stroke["union"]] = stroke["base"] + shift
    obj.data.attributes["position"].data.foreach_set("vector", stroke["points"].ravel())
    obj.data.update_tag()
    stroke["moved"] = True
    return True


def end():
    stroke, STATE["stroke"] = STATE["stroke"], None
    if stroke is None or not stroke["moved"]:
        return False, None, 0
    surface.mark_changed()
    return True, "Deformed {} vertices".format(len(stroke["union"])), 1 if steps.push("Deform") else 0
