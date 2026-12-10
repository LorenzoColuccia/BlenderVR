import bpy
from mathutils import Matrix, Quaternion, Vector

from . import (brush_look, icons, line_tools, mask_ops, mirror_frame, panel_extras, shape_ops, steps,
               surface)
from .brush_settings import BrushSettings
from .index import INDEX
from .scene_clay import ClayScene
from .scene_collections import CollectionScene
from .scene_color import ColorScene
from .scene_dyntopo import DyntopoScene
from .scene_files import FileScene
from .scene_images import ImageScene
from .scene_look import LookScene
from .scene_modeling import ModelingScene
from .scene_multires import MultiresScene
from .sculpt_bridge import SculptBridge


def box_distance(obj, point):
    corners = [Vector(c) for c in obj.bound_box]
    low = [min(c[i] for c in corners) for i in range(3)]
    high = [max(c[i] for c in corners) for i in range(3)]
    world = obj.matrix_world
    local = world.inverted_safe() @ point
    clamped = Vector([min(max(local[i], low[i]), high[i]) for i in range(3)])
    return (world @ clamped - point).length


class BlenderScene(ModelingScene, ClayScene, ImageScene, LookScene, CollectionScene, FileScene, ColorScene,
                  MultiresScene, DyntopoScene):
    def __init__(self):
        self.bridge = SculptBridge()
        self.settings = BrushSettings()
        self.look_forget()
        self.setup_modeling()

    def sculpt_target(self):
        return self.bridge.target()

    def active_name(self):
        active = bpy.context.view_layer.objects.active
        return active.name if active is not None else None

    def sculpt_brush(self):
        return self.bridge.brush_kind()

    def mirror_frame(self):
        return mirror_frame.frame(self.sculpt_target() or self.edit_target())

    def brush_look(self):
        return brush_look.look(self.settings)

    def brush_catalog(self):
        return icons.load()

    def line_gesture(self, tool, origin, forward, up):
        surface.mark_changed()
        return line_tools.apply(tool, origin, forward, up)

    def panel_state(self):
        state = self.settings.state()
        if state.get("mode") == "EDIT":
            state.update(self.edit.state())
        target = mask_ops.sculpt_object()
        if target is not None:
            state["voxel"] = mask_ops.voxel_size(target)
            state["voxel_grid"] = mask_ops.voxel_grid(target)
        return panel_extras.add(state)

    def set_brush(self, name):
        return self.settings.set_brush(name)

    def set_strength(self, value):
        self.settings.set_strength(value)

    def flip_direction(self):
        return self.settings.flip_direction()

    def set_mirror(self, axis, on):
        self.settings.set_mirror(axis, on)

    def set_mode(self, mode):
        return self.switch_mode(mode)

    def sculpt_hit(self, origin, direction):
        return self.bridge.hit(origin, direction)

    def sculpt_touch(self, center, radius):
        return self.bridge.touch(center, radius)

    def sculpt_begin(self):
        self.bridge.begin()

    def sculpt_dab(self, points, pressure, radius, origin, mode="NORMAL"):
        surface.mark_changed()
        return self.bridge.dab(points, pressure, radius, origin, mode)

    def sculpt_end(self):
        self.bridge.end()

    def close(self):
        self.bridge.close()
        self.look_forget()
        mask_ops.forget()
        shape_ops.sweep()

    def get_pose(self, name):
        loc, rot, _ = bpy.data.objects[name].matrix_world.decompose()
        return (tuple(loc), tuple(rot))

    def set_pose(self, name, pose):
        obj = bpy.data.objects.get(name)
        if obj is None:
            return
        scale = obj.matrix_world.to_scale()
        obj.matrix_world = Matrix.LocRotScale(Vector(pose[0]), Quaternion(pose[1]), scale)

    def get_scale(self, name):
        return tuple(bpy.data.objects[name].matrix_world.to_scale())

    def set_transform(self, name, loc, rot, scale):
        obj = bpy.data.objects.get(name)
        if obj is None:
            return
        obj.matrix_world = Matrix.LocRotScale(Vector(loc), Quaternion(rot), Vector(scale))

    def gap(self, name, point):
        obj = bpy.data.objects.get(name)
        if obj is None:
            return float("inf")
        image = self.image_gap(obj, point)
        return box_distance(obj, Vector(point)) if image is None else image

    def nearest(self, point, radius):
        point = Vector(point)
        best = None
        for obj in INDEX.shortlist(point, radius):
            image = self.image_gap(obj, point)
            gap = box_distance(obj, point) if image is None else image
            if gap <= radius and (best is None or gap < best[0]):
                best = (gap, obj.name)
        return None if best is None else best[1]

    def pick(self, origin, direction, limit=1000.0):
        context = bpy.context
        depsgraph = context.evaluated_depsgraph_get()
        hit, location, _, _, obj, _ = context.scene.ray_cast(
            depsgraph, Vector(origin), Vector(direction), distance=limit)
        original = (obj.original or obj) if hit and obj is not None else None
        mesh_hit = None
        if original is not None and not original.hide_select:
            mesh_hit = (tuple(location), original.name)
        return self.pick_with_images(origin, direction, limit, mesh_hit)

    def selected(self):
        return [o.name for o in bpy.context.view_layer.objects.selected if o is not None]

    def select_only(self, name):
        layer = bpy.context.view_layer
        for obj in list(layer.objects.selected):
            if obj is not None:
                obj.select_set(False)
        target = bpy.data.objects[name]
        target.select_set(True)
        layer.objects.active = target

    def deselect_all(self):
        for obj in list(bpy.context.view_layer.objects.selected):
            if obj is not None:
                obj.select_set(False)

    def box(self, name):
        obj = bpy.data.objects.get(name)
        if obj is None:
            return []
        image = self.image_box(obj)
        if image is not None:
            return image
        world = obj.matrix_world
        return [tuple(world @ Vector(c)) for c in obj.bound_box]

    def undo_push(self, label):
        if self.bridge.target() is not None or self.edit_target() is not None:
            return False
        return steps.push(label)

    def snapshot(self):
        return [{"name": o.name, "m": [list(row) for row in o.matrix_world]}
                for o in bpy.data.objects]

    def restore(self, items):
        missing = []
        for item in items:
            obj = bpy.data.objects.get(item["name"])
            if obj is None:
                missing.append(item["name"])
            else:
                obj.matrix_world = Matrix(item["m"])
        return missing
