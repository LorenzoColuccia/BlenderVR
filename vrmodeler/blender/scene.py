import bpy
from mathutils import Matrix, Quaternion, Vector


def box_distance(obj, point):
    corners = [Vector(c) for c in obj.bound_box]
    low = [min(c[i] for c in corners) for i in range(3)]
    high = [max(c[i] for c in corners) for i in range(3)]
    world = obj.matrix_world
    local = world.inverted_safe() @ point
    clamped = Vector([min(max(local[i], low[i]), high[i]) for i in range(3)])
    return (world @ clamped - point).length


class BlenderScene:
    def candidates(self):
        layer = bpy.context.view_layer
        return [o for o in layer.objects
                if not o.hide_select and o.visible_get(view_layer=layer)]

    def get_pose(self, name):
        loc, rot, _ = bpy.data.objects[name].matrix_world.decompose()
        return (tuple(loc), tuple(rot))

    def set_pose(self, name, pose):
        obj = bpy.data.objects[name]
        scale = obj.matrix_world.to_scale()
        obj.matrix_world = Matrix.LocRotScale(Vector(pose[0]), Quaternion(pose[1]), scale)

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

    def select(self, name):
        layer = bpy.context.view_layer
        for obj in layer.objects:
            if obj.select_get():
                obj.select_set(False)
        target = bpy.data.objects[name]
        target.select_set(True)
        layer.objects.active = target

    def undo_push(self, label):
        windows = bpy.context.window_manager.windows
        if bpy.app.background or not windows:
            return
        with bpy.context.temp_override(window=windows[0]):
            bpy.ops.ed.undo_push(message=label)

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
