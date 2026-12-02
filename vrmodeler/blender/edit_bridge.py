import time

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_line

from . import edit_live, edit_overlay, steps

KINDS = ("VERT", "EDGE", "FACE")
REFRESH = 5.0
OPS = {"subdivide": ("subdivide", {"number_cuts": 1}), "fill": ("edge_face_add", {}),
       "bridge": ("bridge_edge_loops", {}), "merge": ("merge", {"type": "CENTER"}),
       "dissolve": ("dissolve_mode", {}), "delete": ("delete", {}),
       "duplicate": ("duplicate", {}), "smooth": ("vertices_smooth", {"factor": 0.5}),
       "flip": ("flip_normals", {}), "recalc": ("normals_make_consistent", {"inside": False}),
       "shade_smooth": ("faces_shade_smooth", {}), "shade_flat": ("faces_shade_flat", {})}


def edit_object():
    obj = bpy.context.view_layer.objects.active
    if obj is None or obj.type != "MESH" or obj.mode != "EDIT":
        return None
    return obj


def select_kind():
    chosen = bpy.context.scene.tool_settings.mesh_select_mode
    return KINDS[next((i for i in range(3) if chosen[i]), 2)]


def deselect_all(bm):
    for seq in (bm.verts, bm.edges, bm.faces):
        for element in seq:
            element.select = False


def segment_gap(point, edge):
    a, b = edge.verts[0].co, edge.verts[1].co
    closest, factor = intersect_point_line(point, a, b)
    closest = a if factor < 0.0 else b if factor > 1.0 else closest
    return (closest - point).length


class EditBridge:
    def __init__(self):
        self.tree = None
        self.key = None
        self.built = 0.0
        self.counts = None
        self.live = edit_live.Live()

    def mesh(self):
        obj = edit_object()
        return (obj, bmesh.from_edit_mesh(obj.data)) if obj is not None else (None, None)

    def tree_for(self, obj, bm):
        key = (obj.name, len(bm.verts), len(bm.faces), edit_overlay.version())
        now = time.perf_counter()
        if self.tree is None or self.key != key or now - self.built > REFRESH:
            for seq in (bm.verts, bm.edges, bm.faces):
                seq.index_update()
                seq.ensure_lookup_table()
            self.tree = BVHTree.FromBMesh(bm)
            self.key = key
            self.built = now
            self.counts = (sum(1 for v in bm.verts if v.select), len(bm.verts))
        return self.tree

    def state(self):
        obj, bm = self.mesh()
        if obj is None:
            return {}
        self.tree_for(obj, bm)
        chosen = bpy.context.scene.tool_settings.mesh_select_mode
        return {"select_mode": tuple(bool(v) for v in chosen), "counts": self.counts}

    def pick(self, origin, direction):
        obj, bm = self.mesh()
        if obj is None or self.live.active():
            return None
        tree = self.tree_for(obj, bm)
        inverse = obj.matrix_world.inverted_safe()
        start = inverse @ Vector(origin)
        heading = (inverse.to_3x3() @ Vector(direction)).normalized()
        loc, _, index, _ = tree.ray_cast(start, heading)
        if loc is None or index is None or index >= len(bm.faces) or bm.faces[index].hide:
            return None
        face = bm.faces[index]
        world = obj.matrix_world
        kind = select_kind()
        if kind == "VERT":
            element = min(face.verts, key=lambda v: (v.co - loc).length)
            verts = [element]
        elif kind == "EDGE":
            element = min(face.edges, key=lambda e: segment_gap(loc, e))
            verts = list(element.verts)
        else:
            element, verts = face, list(face.verts)
        return {"kind": kind, "index": element.index, "point": tuple(world @ loc),
                "points": [tuple(world @ v.co) for v in verts]}

    def element(self, bm, element):
        seq = {"VERT": bm.verts, "EDGE": bm.edges, "FACE": bm.faces}[element["kind"]]
        seq.ensure_lookup_table()
        index = element["index"]
        return seq[index] if 0 <= index < len(seq) else None

    def select(self, element, extend):
        obj, bm = self.mesh()
        found = None if obj is None else self.element(bm, element)
        if found is None:
            return False
        if extend:
            found.select_set(not found.select)
        else:
            deselect_all(bm)
            found.select_set(True)
        bm.select_history.clear()
        if found.select:
            bm.select_history.add(found)
        bm.select_flush_mode()
        bmesh.update_edit_mesh(obj.data, loop_triangles=False, destructive=False)
        edit_overlay.mark_changed()
        return steps.push("Select")

    def select_all(self, action):
        if edit_object() is None or not steps.call(bpy.ops.mesh.select_all, action=action):
            return False
        edit_overlay.mark_changed()
        return steps.push("(De)select All")

    def set_select_mode(self, index):
        if edit_object() is not None:
            steps.call(bpy.ops.mesh.select_mode, type=KINDS[index])
            edit_overlay.mark_changed()

    def op(self, name):
        if edit_object() is None or name not in OPS:
            return False
        op_name, kwargs = OPS[name]
        if name == "delete":
            kwargs = {"type": select_kind()}
        if not steps.call(getattr(bpy.ops.mesh, op_name), **kwargs):
            return False
        edit_overlay.mark_changed()
        return steps.push(name.replace("_", " ").title())

    def begin(self, tool, element, options):
        obj, bm = self.mesh()
        found = None if obj is None else self.element(bm, element)
        if found is None:
            return False
        return self.live.begin(obj, bm, tool, found, options)

    def update(self, value):
        self.live.update(edit_object(), value)

    def end(self, commit, label):
        changed = self.live.end(edit_object(), commit)
        return changed and steps.push(label if commit else "Select")
