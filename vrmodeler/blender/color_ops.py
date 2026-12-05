import bpy
import numpy as np
from mathutils import Vector

from ..core import color_spec
from . import mask_ops, scene_look, steps
from .deform_ops import HIDDEN, MASK, read

NO_OBJECT = "No object in Sculpt Mode"
NO_COLOR = "No colors painted on this object yet"
MISS = "Aim at the object to pick a color"
ALL_MASKED = "Everything is masked or hidden"
MIN_WEIGHT = 1e-3


def paint_settings():
    return bpy.context.scene.tool_settings.sculpt


def source():
    paint = paint_settings()
    if paint is None:
        return None
    unified = paint.unified_paint_settings
    return unified if unified.use_unified_color else paint.brush


def current():
    found = source()
    return None if found is None else tuple(found.color)[:3]


def shown():
    try:
        return scene_look.settings().shading.color_type == "VERTEX"
    except (AttributeError, RuntimeError, ReferenceError):
        return False


def state():
    paint = paint_settings()
    brush = paint.brush if paint is not None else None
    if brush is None or brush.sculpt_brush_type != "PAINT" or current() is None:
        return None
    return {"color": current(), "show": shown()}


def set_color(rgb):
    found = source()
    if found is None:
        return False
    found.color = tuple(rgb[:3])
    return True


def ensure(mesh):
    layers = mesh.color_attributes
    if layers.active_color is not None:
        return layers.active_color
    if len(layers):
        layers.active_color = layers[0]
        return layers[0]
    made = layers.new(name="Color", type="FLOAT_COLOR", domain="POINT")
    made.data.foreach_set("color", np.ones(len(made.data) * 4, dtype=np.float32))
    layers.active_color = made
    layers.render_color_index = len(layers) - 1
    return made


def weights(mesh, attribute):
    found = np.ones(len(mesh.vertices), dtype=np.float32)
    mask = read(mesh, MASK, "value", np.float32, 1)
    if mask is not None:
        found = found - mask
    hidden = read(mesh, HIDDEN, "value", bool, 1)
    if hidden is not None:
        found = np.where(hidden, 0.0, found).astype(np.float32)
    if attribute.domain == "CORNER":
        corner = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", corner)
        found = found[corner]
    return found


def fill():
    obj = mask_ops.sculpt_object()
    rgb = current()
    if obj is None or rgb is None:
        return False, NO_OBJECT, 0
    if mask_ops.dyntopo_on(obj):
        return False, mask_ops.WITH_DYNTOPO, 0
    mesh = obj.data
    attribute = ensure(mesh)
    weight = weights(mesh, attribute)
    count = len(attribute.data)
    if len(weight) != count:
        return False, NO_COLOR, 0
    touched = int(np.count_nonzero(weight > MIN_WEIGHT))
    if not touched:
        return False, ALL_MASKED, 0
    old = np.empty(count * 4, dtype=np.float32)
    attribute.data.foreach_get("color_srgb", old)
    old = old.reshape(-1, 4)
    target = np.array([*rgb, 1.0], dtype=np.float32)
    new = old + (target - old) * weight[:, None]
    attribute.data.foreach_set("color_srgb", new.ravel())
    mesh.update_tag()
    text = f"Filled {touched} vertices with {color_spec.to_hex(rgb)}"
    return True, text, 1 if steps.push("Fill color") else 0


def sample(obj, mesh, attribute, face, location):
    corners = mesh.polygons[face].loop_indices
    best = min(corners, key=lambda c: (mesh.vertices[mesh.loops[c].vertex_index].co - location).length_squared)
    index = mesh.loops[best].vertex_index if attribute.domain == "POINT" else best
    return tuple(attribute.data[index].color_srgb)[:3]


def pick(origin, direction):
    obj = mask_ops.sculpt_object()
    if obj is None:
        return None, NO_OBJECT
    if mask_ops.dyntopo_on(obj):
        return None, mask_ops.WITH_DYNTOPO
    mesh = obj.data
    attribute = mesh.color_attributes.active_color
    if attribute is None:
        return None, NO_COLOR
    inverse = obj.matrix_world.inverted_safe()
    found, location, _, face = obj.ray_cast(inverse @ Vector(origin),
                                            (inverse.to_3x3() @ Vector(direction)).normalized())
    if not found:
        return None, MISS
    rgb = sample(obj, mesh, attribute, face, location)
    set_color(rgb)
    return rgb, "Picked " + color_spec.to_hex(rgb)
