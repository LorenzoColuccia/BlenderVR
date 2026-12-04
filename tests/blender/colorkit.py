import numpy as np
from bl import bpy

RED = (0.85, 0.21, 0.21)


def sphere(segments=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=0.5)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="SCULPT")
    return obj


def colours(attribute):
    found = np.empty(len(attribute.data) * 4, dtype=np.float32)
    attribute.data.foreach_get("color_srgb", found)
    return found.reshape(-1, 4)


def paint_attribute(obj, domain="POINT", kind="FLOAT_COLOR", value=(0.2, 0.4, 0.6, 1.0)):
    layer = obj.data.color_attributes.new(name="Paint", type=kind, domain=domain)
    layer.data.foreach_set("color_srgb", np.tile(np.array(value, dtype=np.float32), len(layer.data)))
    obj.data.color_attributes.active_color = layer
    return layer
