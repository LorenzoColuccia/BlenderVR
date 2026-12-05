import bpy
from mathutils import Quaternion, Vector

from ..core import mathx
from .sculpt_bridge import view3d

OPERATORS = {"line_project": ("sculpt", "project_line_gesture"),
             "line_trim": ("sculpt", "trim_line_gesture"),
             "line_mask": ("paint", "mask_line_gesture")}


def aim_view(rv3d, origin, forward, up):
    forward = mathx.normalize(forward)
    rv3d.view_rotation = Quaternion(mathx.q_look(forward, up))
    rv3d.view_distance = 1.0
    rv3d.view_location = Vector(origin) + Vector(forward)
    rv3d.view_perspective = "PERSP"
    rv3d.update()


def apply(tool, origin, forward, up):
    spec = OPERATORS.get(tool)
    found = view3d()
    if spec is None or found is None:
        return False
    window, area, region = found
    rv3d = area.spaces.active.region_3d
    saved = (rv3d.view_location.copy(), rv3d.view_rotation.copy(), rv3d.view_distance,
             rv3d.view_perspective)
    result = set()
    try:
        aim_view(rv3d, origin, forward, up)
        x = region.width // 2
        operator = getattr(getattr(bpy.ops, spec[0]), spec[1])
        with bpy.context.temp_override(window=window, area=area, region=region):
            if operator.poll():
                result = operator("EXEC_DEFAULT", True, xstart=x, xend=x,
                                  ystart=region.height // 4, yend=region.height * 3 // 4,
                                  flip=False, use_front_faces_only=False,
                                  use_limit_to_segment=False)
    finally:
        (rv3d.view_location, rv3d.view_rotation, rv3d.view_distance,
         rv3d.view_perspective) = saved
        rv3d.update()
    return "FINISHED" in result
