import bpy
import numpy as np
from mathutils import Vector

from . import deform_flow, mask_ops, steps, surface
from .deform_geo import falloff, inside, rotation_vector, turned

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
    return (len(mesh.vertices) <= MAX_VERTICES and mesh.shape_keys is None
            and mask_ops.multires_of(obj) is None)


def refusal(obj):
    if obj.data.shape_keys is not None:
        return NEED_KEYS
    if mask_ops.multires_of(obj) is not None:
        return mask_ops.WITH_MULTIRES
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


def probe(center, radius):
    obj = mask_ops.sculpt_object()
    if obj is None or not usable(obj):
        return 0
    points = points_of(obj.data)
    local, size = sphere(obj, center, radius)
    found = [inside(points, local * sign, size)[0] for sign in mirror_signs(obj)]
    return len(np.unique(np.concatenate(found))) if found else 0


def capture(obj, points, center, radius, strength, kind="smooth"):
    local, size = sphere(obj, center, radius)
    mask = read(obj.data, MASK, "value", np.float32, 1)
    hidden = read(obj.data, HIDDEN, "value", bool, 1)
    parts = []
    for sign in mirror_signs(obj):
        index, distance = inside(points, local * sign, size)
        weight = strength * falloff(distance, size, kind)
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


def begin(center, radius, strength, kind="smooth", continuous=False):
    STATE["why"] = None
    STATE["stroke"] = None
    obj = mask_ops.sculpt_object()
    if obj is None:
        return 0
    if not usable(obj):
        STATE["why"] = refusal(obj)
        return 0
    points = points_of(obj.data)
    parts = capture(obj, points, center, radius, strength, kind)
    if not parts:
        local, size = sphere(obj, center, radius)
        if len(inside(points, local, size)[0]):
            STATE["why"] = ALL_MASKED
        return 0
    union = np.unique(np.concatenate([index for index, _, _ in parts]))
    where = [np.searchsorted(union, index) for index, _, _ in parts]
    world = obj.matrix_world.to_3x3()
    linear = np.array(world.inverted_safe(), dtype=np.float32)
    turn = np.array(world.normalized(), dtype=np.float32)
    local, size = sphere(obj, center, radius)
    flow = None
    if continuous:
        flow = deform_flow.start(points.copy(), local, size, strength, kind, mirror_signs(obj),
                                 read(obj.data, MASK, "value", np.float32, 1),
                                 read(obj.data, HIDDEN, "value", bool, 1))
    STATE["stroke"] = {"name": obj.name, "points": points, "union": union, "base": points[union],
                       "parts": [(w, weight, sign) for w, (_, weight, sign) in zip(where, parts)],
                       "start": np.array(center, dtype=np.float32), "linear": linear, "turn": turn,
                       "centre": local, "moved": False, "flow": flow, "radius": radius}
    return len(union)


def pull_direction():
    stroke = STATE["stroke"]
    obj = bpy.data.objects.get(stroke["name"]) if stroke else None
    if obj is None:
        return None
    normals = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertex_normals.foreach_get("vector", normals)
    normals = normals.reshape(-1, 3)
    total = np.zeros(3, dtype=np.float32)
    for where, weight, sign in stroke["parts"]:
        total += (normals[stroke["union"][where]] * weight[:, None]).sum(axis=0) * sign
    world = stroke["linear"].T @ total
    size = float(np.linalg.norm(world))
    return tuple(float(c) for c in world / size) if size > 1e-6 else None


def write(obj, stroke, points):
    obj.data.attributes["position"].data.foreach_set("vector", points.ravel())
    obj.data.update_tag()
    stroke["moved"] = True


def move(center, rotation=None):
    stroke = STATE["stroke"]
    obj = bpy.data.objects.get(stroke["name"]) if stroke else None
    if obj is None or obj.mode != "SCULPT":
        return False
    delta = stroke["linear"] @ (np.array(center, dtype=np.float32) - stroke["start"])
    spin = np.zeros(3, dtype=np.float32) if rotation is None else \
        stroke["turn"].T @ rotation_vector(rotation)
    if stroke["flow"] is not None:
        local = sphere(obj, center, stroke["radius"])[0]
        if deform_flow.step(stroke["flow"], local, spin):
            write(obj, stroke, stroke["flow"]["points"])
        return True
    size = float(np.linalg.norm(spin))
    shift = np.zeros_like(stroke["base"])
    for where, weight, sign in stroke["parts"]:
        shift[where] += weight[:, None] * (delta * sign)
        if size > 1e-9:
            handed = float(np.prod(sign))
            rel = stroke["base"][where] - stroke["centre"] * sign
            shift[where] += turned(rel, weight * size, handed * sign * spin) - rel
    stroke["points"][stroke["union"]] = stroke["base"] + shift
    write(obj, stroke, stroke["points"])
    return True


def end():
    stroke, STATE["stroke"] = STATE["stroke"], None
    if stroke is None or not stroke["moved"]:
        return False, None, 0
    surface.mark_changed()
    flow = stroke["flow"]
    count = int(flow["touched"].sum()) if flow is not None else len(stroke["union"])
    return True, f"Deformed {count} vertices", 1 if steps.push("Deform") else 0
