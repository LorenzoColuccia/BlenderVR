import bmesh
import bpy
from mathutils import Vector

from . import edit_overlay

TEMP_NAME = ".vrm_live_edit"


def deselect_all(bm):
    for seq in (bm.verts, bm.edges, bm.faces):
        for element in seq:
            element.select = False


def select_new(bm, geom):
    deselect_all(bm)
    for element in geom:
        element.select_set(True)
    bm.select_flush_mode()


def extrude(bm):
    verts = [v for v in bm.verts if v.select]
    edges = [e for e in bm.edges if e.select]
    faces = [f for f in bm.faces if f.select]
    if faces:
        geom = bmesh.ops.extrude_face_region(bm, geom=verts + edges + faces)["geom"]
    elif edges:
        geom = bmesh.ops.extrude_edge_only(bm, edges=edges)["geom"]
    else:
        result = bmesh.ops.extrude_vert_indiv(bm, verts=verts)
        geom = result["verts"] + result["edges"]
    select_new(bm, geom)


def scale_of(obj):
    scale = obj.matrix_world.to_scale()
    return max(1e-6, (abs(scale[0]) + abs(scale[1]) + abs(scale[2])) / 3.0)


class Live:
    def __init__(self):
        self.data = None

    def active(self):
        return self.data is not None

    def begin(self, obj, bm, tool, element, options):
        self.drop()
        changed = not element.select
        if changed:
            if not options.get("extend"):
                deselect_all(bm)
            element.select_set(True)
            bm.select_flush_mode()
        temp = bpy.data.meshes.new(TEMP_NAME)
        snapshot = bm.copy()
        snapshot.to_mesh(temp)
        snapshot.free()
        if tool == "extrude":
            extrude(bm)
        verts = [v for v in bm.verts if v.select]
        self.data = {"name": obj.name, "tool": tool, "temp": temp, "changed": changed, "bm": bm,
                     "verts": verts, "base": [v.co.copy() for v in verts],
                     "options": dict(options)}
        bmesh.update_edit_mesh(obj.data)
        edit_overlay.mark_changed()
        return True

    def matches(self, obj):
        return self.data is not None and obj is not None and obj.name == self.data["name"]

    def restore(self, obj):
        bm = self.data["bm"]
        bm.clear()
        bm.from_mesh(self.data["temp"])
        return bm

    def update(self, obj, value):
        if not self.matches(obj):
            return
        data = self.data
        if data["tool"] in ("move", "extrude"):
            offset = obj.matrix_world.inverted_safe().to_3x3() @ Vector(value)
            for vert, base in zip(data["verts"], data["base"]):
                vert.co = base + offset
            bmesh.update_edit_mesh(obj.data, loop_triangles=True, destructive=False)
        else:
            bm = self.restore(obj)
            amount = float(value) / scale_of(obj)
            if data["tool"] == "inset":
                faces = [f for f in bm.faces if f.select]
                bmesh.ops.inset_region(bm, faces=faces, thickness=amount, depth=0.0,
                                       use_even_offset=True)
            else:
                self.bevel(bm, amount)
            bmesh.update_edit_mesh(obj.data)
        edit_overlay.mark_changed()

    def bevel(self, bm, amount):
        only_verts = bpy.context.scene.tool_settings.mesh_select_mode[:] == (True, False, False)
        if only_verts:
            geom, affect = [v for v in bm.verts if v.select], "VERTICES"
        else:
            geom, affect = [e for e in bm.edges if e.select], "EDGES"
        if not geom:
            return
        result = bmesh.ops.bevel(bm, geom=geom, offset=amount, offset_type="OFFSET",
                                 segments=int(self.data["options"].get("segments", 1)),
                                 profile=0.5, affect=affect, clamp_overlap=True)
        if result["faces"]:
            select_new(bm, result["faces"])

    def end(self, obj, commit):
        if self.data is None:
            return False
        changed = self.data["changed"]
        if self.matches(obj) and not commit:
            self.restore(obj)
            bmesh.update_edit_mesh(obj.data)
        self.drop()
        edit_overlay.mark_changed()
        return commit or changed

    def drop(self):
        if self.data is not None:
            temp = self.data["temp"]
            self.data = None
            try:
                bpy.data.meshes.remove(temp)
            except ReferenceError:
                pass
