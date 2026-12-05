import bpy
import numpy as np
from mathutils import Vector

from ..core import knife
from . import mask_ops, shape_ops

MODIFIER = "VRM Knife"
MARGIN = 1e-4
MAX_FACES = mask_ops.MAX_FACES


def volume(mesh):
    if not len(mesh.vertices) or not len(mesh.polygons):
        return 0.0
    mesh.calc_loop_triangles()
    co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    corners = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", corners)
    points = co.reshape(-1, 3).astype(np.float64)[corners.reshape(-1, 3)]
    return abs(float(np.einsum("ij,ij->i", points[:, 0], np.cross(points[:, 1], points[:, 2])).sum())) / 6.0


def reach_for(obj, points):
    corners = np.array([tuple(obj.matrix_world @ Vector(c)) for c in obj.bound_box])
    low, high = corners.min(axis=0), corners.max(axis=0)
    cloud = np.asarray(points, dtype=np.float64)
    gap = float(np.linalg.norm(cloud.mean(axis=0) - (low + high) / 2.0))
    span = float(np.linalg.norm(cloud.max(axis=0) - cloud.min(axis=0)))
    return 2.0 * (float(np.linalg.norm(high - low)) + gap + span) + 0.1


def problem(obj):
    mesh = obj.data
    if mesh.shape_keys is not None:
        return "Shape keys are not supported"
    if shape_ops.shared(mesh):
        return "Mesh is shared with another object"
    if len(mesh.polygons) > MAX_FACES:
        return "Too many faces for the Knife"
    if shape_ops.open_edges(mesh):
        return "Mesh is not closed"
    return None


def twin(obj):
    piece = obj.copy()
    piece.data = obj.data.copy()
    for collection in obj.users_collection or [bpy.context.scene.collection]:
        collection.objects.link(piece)
    bpy.context.view_layer.update()
    return piece


def inside(piece, tool):
    others = [(mod, mod.show_viewport) for mod in piece.modifiers]
    for mod, _ in others:
        mod.show_viewport = False
    mod = piece.modifiers.new(MODIFIER, "BOOLEAN")
    mod.operation, mod.operand_type, mod.object, mod.solver = "INTERSECT", "OBJECT", tool, "MANIFOLD"
    try:
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        return bpy.data.meshes.new_from_object(piece.evaluated_get(depsgraph), depsgraph=depsgraph)
    finally:
        piece.modifiers.remove(mod)
        for other, shown in others:
            other.show_viewport = shown


def discard_piece(piece):
    mesh = piece.data
    bpy.data.objects.remove(piece, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def slice_object(obj, cutter):
    whole = volume(obj.data)
    tool = shape_ops.helper(cutter)
    piece = twin(obj)
    try:
        mesh = inside(piece, tool)
    finally:
        shape_ops.discard(piece, tool)
    cut = volume(mesh)
    if cut <= MARGIN * whole or cut >= (1.0 - MARGIN) * whole:
        bpy.data.meshes.remove(mesh)
        discard_piece(piece)
        return None, "The beam does not cross the object"
    old = piece.data
    piece.data = mesh
    bpy.data.meshes.remove(old)
    if not shape_ops.stage(obj, cutter, "subtract"):
        discard_piece(piece)
        return None, "Knife failed"
    return piece, None


def apply(points, hint, scale):
    obj = mask_ops.sculpt_object()
    if obj is None:
        return False, "Knife needs Sculpt Mode", 0
    shape_ops.sweep()
    text = problem(obj)
    if text is not None:
        return False, text, 0
    cutter, text = knife.cutter(points, hint, reach_for(obj, points), scale)
    if cutter is None:
        return False, text, 0
    piece, text = slice_object(obj, cutter)
    if piece is None:
        return False, text, 0
    piece.select_set(True)
    return True, f"Cut in two: {obj.name} + {piece.name}", 1
