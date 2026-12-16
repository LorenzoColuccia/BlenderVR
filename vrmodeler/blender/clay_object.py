import zlib

import bpy
import numpy as np

from . import clay_carve, clay_field, clay_repair, shape_ops
from .clay_solid import Solid
from .scene_modeling import changed

CACHE = {}
MAX_HALF = 24.0
PREFIX = "Object volume off: "
KEPT = (".sculpt_mask", ".sculpt_face_set")


def forget():
    CACHE.clear()


def refusal(obj):
    mesh = obj.data
    if not shape_ops.carvable(obj):
        return shape_ops.blocked(obj) or "Mesh is not closed"
    if mesh.uv_layers or mesh.color_attributes or any(name in mesh.attributes for name in KEPT):
        return "It would drop UV maps, colors or masks"
    if any(getattr(mesh, name, False) for name in shape_ops.MIRROR):
        return "Symmetry is not supported yet"
    if np.linalg.det(np.array(obj.matrix_world)[:3, :3]) <= 0.0:
        return "Negative scale is not supported"
    return None


def fingerprint(obj, voxel):
    mesh = obj.data
    matrix = np.array(obj.matrix_world, dtype=np.float64)
    return (obj.name, voxel, len(mesh.vertices), len(mesh.polygons), len(mesh.loops),
            zlib.crc32(clay_carve.read(mesh).tobytes()), zlib.crc32(matrix.tobytes()))


def convert(obj, voxel):
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", tris)
    matrix = np.array(obj.matrix_world, dtype=np.float64)
    world = clay_carve.read(mesh) @ matrix[:3, :3].T.astype(np.float32) + matrix[:3, 3].astype(np.float32)
    tiles, inside = clay_field.convert(world, tris.reshape(-1, 3), voxel)
    return Solid(tiles, inside, voxel)


def solid_for(obj, voxel):
    key = fingerprint(obj, voxel)
    found = CACHE.get(obj.name)
    if found is not None and found[0] == key:
        return found[1]
    CACHE.clear()
    solid = convert(obj, voxel)
    CACHE[obj.name] = (key, solid)
    return solid


def attach(display, obj, kind, radius, right, up, sign, cell):
    text = refusal(obj)
    if text is None and radius / cell > MAX_HALF:
        text = "The brush is too big for this cell size"
    solid = None
    if text is None:
        try:
            solid = solid_for(obj, cell)
        except clay_field.Refused as error:
            text = str(error)
    if solid is None:
        return display, PREFIX + text
    solid.begin(kind, radius, right, up, sign)
    return ObjectVolume(display, solid, obj.name), None


def write_mesh(obj, shape):
    inverse = np.linalg.inv(np.array(obj.matrix_world, dtype=np.float64))
    local = np.asarray(shape["vertices"], dtype=np.float64) @ inverse[:3, :3].T + inverse[:3, 3]
    faces = np.asarray(shape["faces"], dtype=np.int32)
    mesh = obj.data
    mesh.clear_geometry()
    mesh.vertices.add(len(local))
    mesh.vertices.foreach_set("co", local.astype(np.float32).ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * 3)
    mesh.update(calc_edges=True)


class ObjectVolume:
    def __init__(self, display, solid, name):
        self.display, self.solid, self.name = display, solid, name

    def __getattr__(self, name):
        return getattr(self.display, name)

    def grow(self, point, right=None, up=None):
        moved = self.display.grow(point, right, up)
        self.solid.grow(point, right, up)
        return moved

    def finish(self):
        solid, obj = self.solid, bpy.data.objects.get(self.name)
        if not solid.changed:
            return False, "No change"
        solid.leftover = clay_repair.repair(solid, solid.dirty)
        solid.settle()
        shape = solid.shape()
        if obj is None or not len(shape["faces"]):
            CACHE.pop(self.name, None)
            return False, "Nothing left to keep"
        write_mesh(obj, shape)
        CACHE[self.name] = (fingerprint(obj, solid.voxel), solid)
        solid.changed = False
        changed()
        return True, None
