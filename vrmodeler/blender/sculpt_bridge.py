import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

from ..core import mathx
from . import aim_cache

UNDO_STEPS = 256
MIN_VIEW_DISTANCE = 0.2


def view3d():
    if bpy.app.background:
        return None
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if region.type == "WINDOW":
                    return window, area, region
    return None


def object_scale(obj):
    return (obj.matrix_world.to_3x3() @ Vector((1.0, 1.0, 1.0)).normalized()).length


def evaluated_cast(obj, origin, direction):
    found, location, normal, _ = obj.ray_cast(origin, direction,
                                              depsgraph=bpy.context.evaluated_depsgraph_get())
    return (location, normal) if found else None


def evaluated_nearest(obj, point, radius):
    found, location, normal, _ = obj.closest_point_on_mesh(
        point, distance=radius, depsgraph=bpy.context.evaluated_depsgraph_get())
    return (location, normal, (location - point).length) if found else None


def element(region, rv3d, location, index, pressure):
    mouse = view3d_utils.location_3d_to_region_2d(region, rv3d, Vector(location))
    if mouse is None:
        mouse = Vector((region.width / 2.0, region.height / 2.0))
    return {"name": "", "location": tuple(location), "mouse": tuple(mouse),
            "mouse_event": tuple(mouse), "pressure": pressure, "size": 50.0,
            "x_tilt": 0.0, "y_tilt": 0.0, "time": 0.0, "is_start": index == 0}


class SculptBridge:
    def __init__(self):
        self.align_view = True
        self.saved_view = None
        self.saved_brush = None
        self.saved_undo = None
        self.mesh = aim_cache.AimMesh()
        self.stroking = False

    def target(self):
        obj = bpy.context.view_layer.objects.active
        if obj is None or obj.mode != "SCULPT":
            return None
        return obj.name

    def cast(self, obj, origin, direction):
        if not aim_cache.usable(obj):
            return evaluated_cast(obj, origin, direction)
        found = self.mesh.current(obj, self.stroking).cast(origin, direction)
        if found is None:
            return None
        distance, normal = found
        return origin + direction * distance, Vector(normal)

    def hit(self, origin, direction):
        name = self.target()
        if name is None:
            return None
        obj = bpy.data.objects[name]
        world = obj.matrix_world
        inverse = world.inverted_safe()
        local_origin = inverse @ Vector(origin)
        local_direction = (inverse.to_3x3() @ Vector(direction)).normalized()
        found = self.cast(obj, local_origin, local_direction)
        if found is None:
            return None
        location, normal = found
        world_normal = (inverse.transposed().to_3x3() @ normal).normalized()
        return (world @ location - Vector(origin)).length, tuple(world_normal)

    def nearest(self, obj, point, radius):
        if not aim_cache.usable(obj):
            return evaluated_nearest(obj, point, radius)
        found = self.mesh.current(obj, self.stroking).closest(point, radius)
        if found is None:
            return None
        location, normal, gap = found
        return Vector(location), Vector(normal), gap

    def touch(self, center, radius):
        name = self.target()
        if name is None:
            return None
        obj = bpy.data.objects[name]
        world = obj.matrix_world
        inverse = world.inverted_safe()
        found = self.nearest(obj, inverse @ Vector(center), radius / max(object_scale(obj), 1e-6))
        if found is None:
            return None
        point = world @ found[0]
        normal = (inverse.transposed().to_3x3() @ found[1]).normalized()
        return tuple(point), tuple(normal), (point - Vector(center)).length

    def paint(self):
        return bpy.context.scene.tool_settings.sculpt

    def brush_kind(self):
        paint = self.paint()
        brush = paint.brush if paint else None
        return "" if brush is None else brush.sculpt_brush_type

    def begin(self):
        self.stroking = True
        found = view3d()
        if found is not None:
            rv3d = found[1].spaces.active.region_3d
            self.saved_view = (rv3d.view_location.copy(), rv3d.view_rotation.copy(),
                               rv3d.view_distance, rv3d.view_perspective)
        paint = self.paint()
        brush = paint.brush if paint else None
        if brush is not None:
            ups = paint.unified_paint_settings
            self.saved_brush = (brush.use_locked_size, brush.unprojected_size, brush.falloff_shape,
                                ups.use_locked_size, ups.unprojected_size)
            brush.use_locked_size = "SCENE"
            brush.falloff_shape = "SPHERE"
            ups.use_locked_size = "SCENE"
        prefs = bpy.context.preferences.edit
        if self.saved_undo is None and prefs.undo_steps < UNDO_STEPS:
            self.saved_undo = prefs.undo_steps
            prefs.undo_steps = UNDO_STEPS

    def look_at(self, rv3d, origin, tip):
        direction = mathx.sub(tip, origin)
        if mathx.length(direction) > 1e-6:
            rv3d.view_rotation = Quaternion(mathx.q_look(mathx.normalize(direction)))
        rv3d.view_location = tip
        rv3d.view_distance = max(MIN_VIEW_DISTANCE, mathx.length(direction))
        rv3d.view_perspective = "PERSP"
        rv3d.update()

    def dab(self, points, pressure, radius, origin, mode="NORMAL"):
        found = view3d()
        paint = self.paint()
        if found is None or paint is None or paint.brush is None:
            return False
        window, area, region = found
        rv3d = area.spaces.active.region_3d
        brush = paint.brush
        name = self.target()
        scale = object_scale(bpy.data.objects[name]) if name else 1.0
        size = radius * 2.0 / max(scale, 1e-6)
        brush.unprojected_size = size
        paint.unified_paint_settings.unprojected_size = size
        if self.align_view:
            self.look_at(rv3d, origin, points[-1])
        elements = [element(region, rv3d, p, i, pressure) for i, p in enumerate(points)]
        with bpy.context.temp_override(window=window, area=area, region=region):
            result = bpy.ops.sculpt.brush_stroke("EXEC_DEFAULT", True, stroke=elements,
                                                 mode=mode, override_location=True)
        return "FINISHED" in result

    def end(self):
        self.stroking = False
        found = view3d()
        if found is not None and self.saved_view is not None:
            rv3d = found[1].spaces.active.region_3d
            (rv3d.view_location, rv3d.view_rotation,
             rv3d.view_distance, rv3d.view_perspective) = self.saved_view
            rv3d.update()
        self.saved_view = None
        paint = self.paint()
        if paint is not None and paint.brush is not None and self.saved_brush is not None:
            brush = paint.brush
            ups = paint.unified_paint_settings
            (brush.use_locked_size, brush.unprojected_size, brush.falloff_shape,
             ups.use_locked_size, ups.unprojected_size) = self.saved_brush
        self.saved_brush = None

    def close(self):
        self.stroking = False
        self.mesh = aim_cache.AimMesh()
        if self.saved_undo is not None:
            bpy.context.preferences.edit.undo_steps = self.saved_undo
            self.saved_undo = None
