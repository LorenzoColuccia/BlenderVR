import bpy
import numpy as np

from . import mask_ops

PREFIX = "vrm_shape"
MODIFIER = "VRM Shape"
OPERATIONS = {"add": "UNION", "subtract": "DIFFERENCE"}
MIRROR = ("use_mirror_x", "use_mirror_y", "use_mirror_z")
MAX_FACES = mask_ops.MAX_FACES


def sweep():
    for obj in [o for o in bpy.data.objects if o.name.startswith(PREFIX) and not o.users_collection]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in [m for m in bpy.data.meshes if m.name.startswith(PREFIX) and m.users == 0]:
        bpy.data.meshes.remove(mesh)


def helper(shape):
    mesh = bpy.data.meshes.new(PREFIX)
    mesh.from_pydata(shape["vertices"], [], shape["faces"])
    mesh.update()
    if shape.get("smooth"):
        mesh.shade_smooth()
    return bpy.data.objects.new(PREFIX, mesh)


def open_edges(mesh):
    count = len(mesh.loops)
    if not count:
        return 0
    edge = np.empty(count, dtype=np.int32)
    mesh.loops.foreach_get("edge_index", edge)
    uses = np.bincount(edge, minlength=len(mesh.edges))
    return int(np.count_nonzero((uses == 1) | (uses > 2)))


def copies(obj, shape):
    axes = [i for i, name in enumerate(MIRROR) if getattr(obj.data, name, False)]
    out = [shape]
    if not axes or not len(shape["faces"]):
        return out
    world = np.array(obj.matrix_world)
    inverse = np.array(obj.matrix_world.inverted_safe())
    base = np.asarray(shape["vertices"], dtype=np.float64)
    local = base @ inverse[:3, :3].T + inverse[:3, 3]
    for mask in range(1, 1 << len(axes)):
        sign = np.ones(3)
        for bit, axis in enumerate(axes):
            if mask >> bit & 1:
                sign[axis] = -1.0
        flip = int(np.count_nonzero(sign < 0.0)) % 2
        moved = (local * sign) @ world[:3, :3].T + world[:3, 3]
        faces = [tuple(face[::-1] if flip else face) for face in shape["faces"]]
        out.append({"vertices": moved.tolist(), "faces": faces, "smooth": shape.get("smooth")})
    return out


def merged(parts):
    vertices, faces = [], []
    for part in parts:
        shift = len(vertices)
        vertices += [tuple(vertex) for vertex in part["vertices"]]
        faces += [tuple(i + shift for i in face) for face in part["faces"]]
    return {"vertices": vertices, "faces": faces, "smooth": parts[0].get("smooth")}


def box(vertices):
    points = np.asarray(vertices, dtype=np.float64).reshape(-1, 3)
    return points.min(axis=0), points.max(axis=0)


def apart(a, b):
    return bool(np.any(a[1] < b[0]) or np.any(b[1] < a[0]))


def groups(parts):
    boxes, members = [], []
    for part in parts:
        mine = box(part["vertices"])
        for taken, items in zip(boxes, members):
            if all(apart(mine, other) for other in taken):
                taken.append(mine)
                items.append(part)
                break
        else:
            boxes.append([mine])
            members.append([part])
    return [merged(items) for items in members]


def overlaps(obj, vertices):
    points = np.asarray(vertices, dtype=np.float64).reshape(-1, 3)
    inverse = np.array(obj.matrix_world.inverted_safe())
    local = points @ inverse[:3, :3].T + inverse[:3, 3]
    box = np.array([tuple(corner) for corner in obj.bound_box], dtype=np.float64)
    return bool(np.all(local.min(axis=0) <= box.max(axis=0))
                and np.all(local.max(axis=0) >= box.min(axis=0)))


def shared(mesh):
    return mesh.users - (1 if mesh.use_fake_user else 0) > 1


def blocked(obj):
    mesh = obj.data
    flat = mask_ops.not_flat(obj)
    if flat is not None:
        return flat
    if mesh.shape_keys is not None:
        return "Shape keys are not supported"
    if shared(mesh):
        return "Mesh is shared with another object"
    if len(mesh.polygons) > MAX_FACES:
        return "Too many faces for Clay"
    return None


def carvable(obj):
    return blocked(obj) is None and not open_edges(obj.data)


def problem(obj, parts, sign):
    mesh = obj.data
    if sign not in OPERATIONS or not len(parts[0]["faces"]):
        return "Clay failed"
    text = blocked(obj)
    if text is not None:
        return text
    if sign == "subtract" and not any(overlaps(obj, part["vertices"]) for part in parts):
        return "Nothing to subtract here"
    if open_edges(mesh):
        return "Mesh is not closed"
    return None


def counts(obj):
    return (len(obj.data.vertices), len(obj.data.polygons))


def cut(obj, tool, operation, undo=True):
    mod = obj.modifiers.new(MODIFIER, "BOOLEAN")
    mod.operation = operation
    mod.operand_type = "OBJECT"
    mod.object = tool
    mod.solver = "MANIFOLD"
    name = mod.name
    obj.modifiers.move(len(obj.modifiers) - 1, 0)
    return mask_ops.run(bpy.ops.object.modifier_apply, undo, modifier=name)


def discard(obj, tool):
    mesh = tool.data
    for mod in [m for m in obj.modifiers if m.type == "BOOLEAN" and m.object == tool]:
        obj.modifiers.remove(mod)
    bpy.data.objects.remove(tool, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def stage(obj, group, sign, undo=True):
    tool = helper(group)
    try:
        return cut(obj, tool, OPERATIONS[sign], undo)
    finally:
        discard(obj, tool)


def apply(shape, sign, undo=True):
    obj = mask_ops.sculpt_object()
    if obj is None:
        return False, "Clay needs Sculpt Mode", 0
    sweep()
    parts = copies(obj, shape)
    text = problem(obj, parts, sign)
    if text is not None:
        return False, text, 0
    before = counts(obj)
    steps = 0
    for group in groups(parts):
        if sign == "subtract" and not overlaps(obj, group["vertices"]):
            continue
        if not stage(obj, group, sign, undo):
            changed = counts(obj) != before
            return changed, "Only part of the Clay applied" if changed else "Clay failed", steps
        steps += 1
    if counts(obj) == before:
        return False, "No change (inside or bad mesh)", steps
    return True, None, steps
