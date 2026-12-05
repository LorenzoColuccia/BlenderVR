import bpy

from ..core import modifiers
from . import steps

AXIS = "use_axis:"


def active_mesh():
    obj = bpy.context.view_layer.objects.active
    return obj if obj is not None and obj.type == "MESH" else None


def get_prop(mod, prop):
    if prop.startswith(AXIS):
        return bool(mod.use_axis[int(prop[len(AXIS):])])
    return getattr(mod, prop)


def set_prop(mod, prop, value):
    if prop.startswith(AXIS):
        axes = list(mod.use_axis)
        axes[int(prop[len(AXIS):])] = bool(value)
        mod.use_axis = axes
    else:
        current = getattr(mod, prop)
        setattr(mod, prop, type(current)(value))


def local_size(obj):
    scale = obj.matrix_world.to_scale()
    sizes = [obj.dimensions[i] / max(abs(scale[i]), 1e-6) for i in range(3)]
    return max(max(sizes), 1e-3)


DEFAULTS = {"REMESH": (("voxel_size", 1.0 / 60.0),), "BEVEL": (("width", 0.02),),
            "SOLIDIFY": (("thickness", 0.02),), "WIREFRAME": (("thickness", 0.01),),
            "DISPLACE": (("strength", 0.05),)}


class ModifierBridge:
    def find(self, name):
        obj = active_mesh()
        mod = obj.modifiers.get(name) if obj is not None else None
        return obj, mod

    def state(self):
        obj = active_mesh()
        if obj is None:
            return []
        out = []
        for mod in obj.modifiers:
            values = {}
            for param in modifiers.params(mod.type):
                try:
                    values[param.prop] = get_prop(mod, param.prop)
                except (AttributeError, IndexError, TypeError):
                    pass
            out.append({"name": mod.name, "type": mod.type, "show": mod.show_viewport,
                        "values": values})
        return out

    def add(self, kind):
        obj = active_mesh()
        if obj is None or kind not in modifiers.SPEC:
            return None
        try:
            mod = obj.modifiers.new(modifiers.label(kind), kind)
        except (RuntimeError, TypeError):
            return None
        if mod is None:
            return None
        size = local_size(obj)
        if kind == "REMESH":
            mod.mode = "VOXEL"
        for prop, factor in DEFAULTS.get(kind, ()):
            set_prop(mod, prop, size * factor)
        return mod.name

    def remove(self, name):
        obj, mod = self.find(name)
        if mod is None:
            return False
        obj.modifiers.remove(mod)
        return True

    def move(self, name, delta):
        obj, mod = self.find(name)
        if mod is None:
            return False
        index = list(obj.modifiers).index(mod)
        target = index + delta
        if not 0 <= target < len(obj.modifiers):
            return False
        obj.modifiers.move(index, target)
        return True

    def apply(self, name):
        obj, mod = self.find(name)
        if mod is None or obj.mode == "EDIT":
            return False
        with bpy.context.temp_override(object=obj, active_object=obj):
            return steps.call(bpy.ops.object.modifier_apply, modifier=name)

    def get(self, name, prop):
        _, mod = self.find(name)
        if mod is None:
            return None
        return mod.show_viewport if prop == "show_viewport" else get_prop(mod, prop)

    def set(self, name, prop, value):
        _, mod = self.find(name)
        if mod is None or value is None:
            return
        if prop == "show_viewport":
            mod.show_viewport = bool(value)
        else:
            set_prop(mod, prop, value)
