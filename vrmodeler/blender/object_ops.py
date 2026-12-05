import bpy

from . import array_ops, steps

PRIMITIVES = {
    "cube": ("primitive_cube_add", lambda s: {"size": s}),
    "uv_sphere": ("primitive_uv_sphere_add", lambda s: {"radius": s / 2.0}),
    "ico_sphere": ("primitive_ico_sphere_add", lambda s: {"radius": s / 2.0, "subdivisions": 2}),
    "cylinder": ("primitive_cylinder_add", lambda s: {"radius": s / 2.0, "depth": s}),
    "cone": ("primitive_cone_add", lambda s: {"radius1": s / 2.0, "depth": s}),
    "torus": ("primitive_torus_add", lambda s: {"major_radius": s * 0.375,
                                                "minor_radius": s * 0.125}),
    "plane": ("primitive_plane_add", lambda s: {"size": s}),
    "monkey": ("primitive_monkey_add", lambda s: {"size": s}),
}
OBJECT_OPS = {
    "shade_smooth": ("shade_smooth", {}),
    "shade_flat": ("shade_flat", {}),
    "duplicate": ("duplicate", {"linked": False}),
    "apply_scale": ("transform_apply", {"location": False, "rotation": False, "scale": True}),
    "delete": ("delete", {"use_global": False, "confirm": False}),
}


def object_mode():
    obj = bpy.context.view_layer.objects.active
    return obj is None or obj.mode == "OBJECT"


def add_primitive(kind, location, size, rotation=None):
    if kind not in PRIMITIVES or not object_mode():
        return False
    name, sizes = PRIMITIVES[kind]
    turn = {} if rotation is None else {"rotation": tuple(rotation)}
    return steps.call(getattr(bpy.ops.mesh, name), location=tuple(location), **turn, **sizes(size))


def object_op(name):
    if name not in OBJECT_OPS or not object_mode():
        return False
    op_name, kwargs = OBJECT_OPS[name]
    done = steps.call(getattr(bpy.ops.object, op_name), **kwargs)
    if done and name == "delete":
        array_ops.discard_orphans()
    return done
