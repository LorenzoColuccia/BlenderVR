import bpy

from .sculpt_bridge import view3d

ESSENTIALS = "brushes/essentials_brushes-mesh_sculpt.blend/Brush/"
DIRECTIONS = (("ADD", "SUBTRACT"), ("SMOOTH", "ENHANCE_DETAILS"), ("MAGNIFY", "PINCH"),
              ("INFLATE", "DEFLATE"), ("SHARPEN", "SOFTEN"))
MIRROR = ("use_mirror_x", "use_mirror_y", "use_mirror_z")


def opposite(direction):
    for pair in DIRECTIONS:
        if direction in pair:
            return pair[1] if direction == pair[0] else pair[0]
    return None


def override():
    found = view3d()
    if found is None:
        return bpy.context.temp_override()
    window, area, region = found
    return bpy.context.temp_override(window=window, area=area, region=region)


class BrushSettings:
    def active(self):
        return bpy.context.view_layer.objects.active

    def paint(self):
        return bpy.context.scene.tool_settings.sculpt

    def brush(self):
        paint = self.paint()
        return paint.brush if paint is not None else None

    def strength_owner(self):
        paint = self.paint()
        ups = paint.unified_paint_settings
        return ups if ups.use_unified_strength else paint.brush

    def state(self):
        obj = self.active()
        mode = obj.mode if obj is not None else None
        out = {"mode": mode, "can_edit": obj is not None and obj.type == "MESH",
               "object": obj.name if obj is not None else None}
        if mode != "SCULPT":
            return out
        out["mirror"] = tuple(getattr(obj.data, name) for name in MIRROR)
        brush = self.brush()
        if brush is not None:
            out["brush"] = brush.name
            out["strength"] = self.strength_owner().strength
            out["direction"] = brush.direction if opposite(brush.direction) else None
        return out

    def set_brush(self, name):
        try:
            with override():
                result = bpy.ops.brush.asset_activate(asset_library_type="ESSENTIALS",
                                                      asset_library_identifier="",
                                                      relative_asset_identifier=ESSENTIALS + name)
        except RuntimeError:
            return False
        return "FINISHED" in result

    def set_strength(self, value):
        if self.brush() is not None:
            self.strength_owner().strength = min(1.0, max(0.0, value))

    def flip_direction(self):
        brush = self.brush()
        other = opposite(brush.direction) if brush is not None else None
        if other is None:
            return False
        brush.direction = other
        return True

    def set_mirror(self, axis, on):
        obj = self.active()
        if obj is not None and obj.type == "MESH":
            setattr(obj.data, MIRROR[axis], on)

    def set_mode(self, mode):
        obj = self.active()
        if obj is None or obj.type != "MESH" or obj.mode == mode:
            return False
        with override():
            if not bpy.ops.object.mode_set.poll():
                return False
            result = bpy.ops.object.mode_set(mode=mode)
        return "FINISHED" in result
