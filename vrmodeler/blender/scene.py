import bpy
from mathutils import Matrix, Quaternion, Vector

from . import icons, line_tools, surface
from .brush_settings import BrushSettings
from .sculpt_bridge import SculptBridge


def box_distance(obj, point):
    corners = [Vector(c) for c in obj.bound_box]
    low = [min(c[i] for c in corners) for i in range(3)]
    high = [max(c[i] for c in corners) for i in range(3)]
    world = obj.matrix_world
    local = world.inverted_safe() @ point
    clamped = Vector([min(max(local[i], low[i]), high[i]) for i in range(3)])
    return (world @ clamped - point).length


class BlenderScene:
    def __init__(self):
        self.bridge = SculptBridge()
        self.settings = BrushSettings()

    def sculpt_target(self):
        return self.bridge.target()

    def sculpt_brush(self):
        return self.bridge.brush_kind()

    def brush_catalog(self):
        return icons.load()

    def line_gesture(self, tool, origin, forward, up):
        surface.mark_changed()
        return line_tools.apply(tool, origin, forward, up)

    def panel_state(self):
        return self.settings.state()

    def set_brush(self, name):
        return self.settings.set_brush(name)

    def set_strength(self, value):
        self.settings.set_strength(value)

    def flip_direction(self):
        return self.settings.flip_direction()

    def set_mirror(self, axis, on):
        self.settings.set_mirror(axis, on)

    def set_mode(self, mode):
        return self.settings.set_mode(mode)

    def sculpt_hit(self, origin, direction):
        return self.bridge.hit(origin, direction)

    def sculpt_begin(self):
        self.bridge.begin()

    def sculpt_dab(self, points, pressure, radius, origin):
        surface.mark_changed()
        return self.bridge.dab(points, pressure, radius, origin)

    def sculpt_end(self):
        self.bridge.end()

    def close(self):
        self.bridge.close()

    def candidates(self):
        layer = bpy.context.view_layer
        return [o for o in layer.objects
                if not o.hide_select and o.visible_get(view_layer=layer)]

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
        return float("inf") if obj is None else box_distance(obj, Vector(point))

    def nearest(self, point, radius):
        point = Vector(point)
        best = None
        for obj in self.candidates():
            gap = box_distance(obj, point)
            if gap <= radius and (best is None or gap < best[0]):
                best = (gap, obj.name)
        return None if best is None else best[1]

    def pick(self, origin, direction, limit=1000.0):
        context = bpy.context
        depsgraph = context.evaluated_depsgraph_get()
        hit, _, _, _, obj, _ = context.scene.ray_cast(
            depsgraph, Vector(origin), Vector(direction), distance=limit)
        if not hit or obj is None:
            return None
        original = obj.original or obj
        if original.hide_select:
            return None
        return original.name

    def selected(self):
        layer = bpy.context.view_layer
        return [o.name for o in layer.objects if o.select_get()]

    def select_only(self, name):
        layer = bpy.context.view_layer
        for obj in layer.objects:
            if obj.select_get():
                obj.select_set(False)
        target = bpy.data.objects[name]
        target.select_set(True)
        layer.objects.active = target

    def deselect_all(self):
        for obj in bpy.context.view_layer.objects:
            if obj.select_get():
                obj.select_set(False)

    def box(self, name):
        obj = bpy.data.objects.get(name)
        if obj is None:
            return []
        world = obj.matrix_world
        return [tuple(world @ Vector(c)) for c in obj.bound_box]

    def run_in_window(self, op, **kwargs):
        windows = bpy.context.window_manager.windows
        if bpy.app.background or not windows:
            return False
        with bpy.context.temp_override(window=windows[0]):
            if not op.poll():
                return False
            op(**kwargs)
        return True

    def undo_push(self, label):
        if self.bridge.target() is not None:
            return False
        return self.run_in_window(bpy.ops.ed.undo_push, message=label)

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
