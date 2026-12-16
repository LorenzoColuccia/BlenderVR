import bpy

from . import (
    array_ops,
    boolean_ops,
    deform_ops,
    edit_overlay,
    knife_ops,
    mask_ops,
    object_ops,
    origin_ops,
    paths,
    place_ops,
    shape_ops,
    steps,
    surface,
)
from .edit_bridge import EditBridge, edit_object
from .modifier_bridge import ModifierBridge

PREFERENCES = "preferences.json"
TOGGLE = {"OBJECT": "Toggle Object Mode", "SCULPT": "Toggle Sculpt Mode",
          "EDIT": "Toggle Edit Mode"}


def changed():
    surface.mark_changed()
    edit_overlay.mark_changed()


class ModelingScene:
    def setup_modeling(self):
        self.edit = EditBridge()
        self.mods = ModifierBridge()

    def load_preferences(self):
        return paths.load_json(PREFERENCES)

    def save_preferences(self, data):
        try:
            paths.save_json(PREFERENCES, data)
        except OSError:
            pass

    def undo_capacity(self):
        return bpy.context.preferences.edit.undo_steps

    def mask_op(self, name):
        return mask_ops.mask_op(name)

    def voxel_remesh(self):
        return mask_ops.voxel_remesh()

    def set_voxel(self, world):
        mask_ops.set_voxel(world)

    def voxel_faces(self, world):
        target = mask_ops.sculpt_object()
        return None if target is None else mask_ops.estimate(target, world)

    def shape_apply(self, shape, sign):
        result = shape_ops.apply(shape, sign)
        changed()
        return result

    def place_shape(self, kind, sign, center, axes, size):
        result = place_ops.place(kind, sign, center, axes, size)
        changed()
        return result

    def boolean(self, operation):
        result = boolean_ops.apply(operation)
        changed()
        return result

    def array_state(self):
        return array_ops.state()

    def array_start(self, mode):
        result = array_ops.start(mode)
        changed()
        return result

    def array_set(self, prop, value):
        result = array_ops.set_value(prop, value)
        changed()
        return result

    def array_apply(self):
        result = array_ops.apply()
        changed()
        return result

    def array_remove(self):
        result = array_ops.remove()
        changed()
        return result

    def deform_probe(self, center, radius):
        return deform_ops.probe(center, radius)

    def deform_begin(self, center, radius, strength, kind="smooth", continuous=False):
        return deform_ops.begin(center, radius, strength, kind, continuous)

    def deform_pull(self):
        return deform_ops.pull_direction()

    def deform_why(self):
        return deform_ops.why()

    def deform_move(self, center, rotation=None):
        return deform_ops.move(center, rotation)

    def deform_end(self):
        return deform_ops.end()

    def knife_cut(self, points, hint, scale):
        result = knife_ops.apply(points, hint, scale)
        changed()
        return result

    def current_mode(self):
        obj = bpy.context.view_layer.objects.active
        return obj.mode if obj is not None else "OBJECT"

    def edit_target(self):
        obj = edit_object()
        return obj.name if obj is not None else None

    def edit_pick(self, origin, direction):
        return self.edit.pick(origin, direction)

    def edit_select(self, element, extend):
        return self.edit.select(element, extend)

    def edit_select_all(self, action):
        return self.edit.select_all(action)

    def edit_op(self, name):
        return self.edit.op(name)

    def edit_begin(self, tool, element, options):
        return self.edit.begin(tool, element, options)

    def edit_update(self, value):
        self.edit.update(value)

    def edit_end(self, commit, label):
        return self.edit.end(commit, label)

    def set_select_mode(self, index):
        self.edit.set_select_mode(index)

    def add_primitive(self, kind, location, size):
        return object_ops.add_primitive(kind, location, size)

    def object_op(self, name):
        return object_ops.object_op(name)

    def set_origins(self, items):
        return origin_ops.set_origins(items)

    def depth(self, name):
        return origin_ops.depth(name)

    def modifier_state(self):
        return self.mods.state()

    def modifier_add(self, kind):
        name = self.mods.add(kind)
        changed()
        return name

    def modifier_remove(self, name):
        changed()
        return self.mods.remove(name)

    def modifier_move(self, name, delta):
        changed()
        return self.mods.move(name, delta)

    def modifier_apply(self, name):
        changed()
        return self.mods.apply(name)

    def modifier_get(self, name, prop):
        return self.mods.get(name, prop)

    def modifier_set(self, name, prop, value):
        self.mods.set(name, prop, value)
        changed()

    def switch_mode(self, mode):
        if not self.settings.set_mode(mode):
            return 0
        changed()
        return 1 if steps.push(TOGGLE.get(mode, "Toggle Mode")) else 0
