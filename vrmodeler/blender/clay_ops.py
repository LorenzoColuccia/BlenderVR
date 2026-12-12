import bmesh
import bpy

from . import mask_ops, steps

NAME = "Clay"
FACE_LIMIT = 200_000
COARSE = 0.2
VOXELS_PER_RADIUS = 5.0
VOXEL_FLOOR = 0.0005


def collection():
    layer = bpy.context.view_layer.active_layer_collection
    return layer.collection if layer is not None else bpy.context.scene.collection


def fix_normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()


def select_only(obj):
    for other in bpy.context.view_layer.objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def create(shape, radius):
    if not len(shape["faces"]):
        return False, "Clay failed", 0
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(shape["vertices"], [], shape["faces"])
    mesh.update()
    fix_normals(mesh)
    if shape.get("smooth"):
        mesh.shade_smooth()
    mesh.remesh_voxel_size = max(VOXEL_FLOOR, radius / VOXELS_PER_RADIUS)
    obj = bpy.data.objects.new(NAME, mesh)
    collection().objects.link(obj)
    select_only(obj)
    return True, None, 1 if steps.push("New Clay") else 0


def remesh():
    obj = mask_ops.sculpt_object()
    if obj is None:
        return False, None
    if mask_ops.estimate(obj, mask_ops.voxel_size(obj)) < COARSE * len(obj.data.polygons):
        return False, "Not kept uniform: the voxel is much coarser than the mesh"
    done, text = mask_ops.voxel_remesh(FACE_LIMIT)
    return done, ("Not kept uniform: " + text) if text else None
