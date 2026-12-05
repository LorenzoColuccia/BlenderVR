import bpy
import numpy as np
from mathutils import Vector

from . import object_ops, shape_ops

MODIFIER = "VRM Boolean"
LABELS = {"UNION": "Bool +", "DIFFERENCE": "Bool -", "INTERSECT": "Intersect"}
MAX_FACES = shape_ops.MAX_FACES
NEAR = 0.1
NEAR_RATIO = 0.25


def box(obj):
    corners = np.array([tuple(obj.matrix_world @ Vector(c)) for c in obj.bound_box])
    return corners.min(axis=0), corners.max(axis=0)


def gap(a, b):
    low_a, high_a = box(a)
    low_b, high_b = box(b)
    apart = np.maximum(0.0, np.maximum(low_a - high_b, low_b - high_a))
    return float(np.linalg.norm(apart))


def spread(obj):
    low, high = box(obj)
    return float(np.linalg.norm(high - low))


def target_of(layer):
    active = layer.objects.active
    if active is not None and active.type == "MESH" and active.select_get():
        return active
    picked = [o for o in layer.objects.selected if o.type == "MESH"]
    return picked[0] if len(picked) == 1 else None


def nearest(target, layer):
    limit = max(NEAR, NEAR_RATIO * spread(target))
    found = [(gap(target, o), (Vector(o.matrix_world.translation) - target.matrix_world.translation).length, o)
             for o in layer.objects if o is not target and o.type == "MESH" and o.visible_get()]
    found = [item for item in found if item[0] <= limit]
    return [min(found, key=lambda item: item[:2])[2]] if found else []


def operands(target, layer):
    chosen = [o for o in layer.objects.selected if o is not target and o.type == "MESH"]
    return chosen or nearest(target, layer)


def problem(obj, writable):
    mesh = obj.data
    if writable and shape_ops.mask_ops.multires_of(obj) is not None:
        return shape_ops.mask_ops.WITH_MULTIRES
    if writable and mesh.shape_keys is not None:
        return "Shape keys are not supported"
    if writable and shape_ops.shared(mesh):
        return "Mesh is shared with another object"
    if len(mesh.polygons) > MAX_FACES:
        return "Too many faces for a Boolean"
    if shape_ops.open_edges(mesh):
        return f"{obj.name} is not a closed mesh"
    return None


def mesh_of(obj, tool, operation):
    others = [(mod, mod.show_viewport) for mod in obj.modifiers]
    for mod, _ in others:
        mod.show_viewport = False
    mod = obj.modifiers.new(MODIFIER, "BOOLEAN")
    mod.operation, mod.operand_type, mod.object, mod.solver = operation, "OBJECT", tool, "MANIFOLD"
    try:
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        return bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
    finally:
        obj.modifiers.remove(mod)
        for other, shown in others:
            other.show_viewport = shown


def forget(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def combine(target, found, operation):
    original = target.data
    made = []
    text = None
    for operand in found:
        mesh = mesh_of(target, operand, operation)
        made.append(mesh)
        if not len(mesh.polygons):
            text = "The result would be empty"
            break
        target.data = mesh
    if text is not None:
        target.data = original
    for mesh in made:
        if mesh is not target.data and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    return text


def apply(operation):
    if operation not in LABELS:
        return False, "Boolean failed"
    if not object_ops.object_mode():
        return False, "Booleans need Object Mode"
    layer = bpy.context.view_layer
    target = target_of(layer)
    if target is None:
        return False, "Select one mesh object first"
    found = operands(target, layer)
    if not found:
        return False, "No object near the selected one"
    text = problem(target, True) or next(filter(None, (problem(o, False) for o in found)), None)
    if text is None and operation != "UNION" and any(gap(target, o) > 0.0 for o in found):
        text = "The objects do not overlap"
    original = target.data
    if text is None:
        text = combine(target, found, operation)
    if text is not None:
        return False, text
    name = original.name
    if original.users == 0:
        bpy.data.meshes.remove(original)
    target.data.name = name
    names = [o.name for o in found]
    for operand in found:
        forget(operand)
    return True, f"{LABELS[operation]}: {target.name} with {', '.join(names)}"
