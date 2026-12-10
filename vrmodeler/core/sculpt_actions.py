import math

from . import stabilizer
from .toolstate import BRUSH, SHAPE_KINDS, SHAPE_SIGNS

VOXEL_MIN = 0.0005
VOXEL_MAX = 0.1


def voxel_unit(size):
    size = min(VOXEL_MAX, max(VOXEL_MIN, size))
    return math.log(size / VOXEL_MIN) / math.log(VOXEL_MAX / VOXEL_MIN)


def unit_voxel(unit):
    return VOXEL_MIN * (VOXEL_MAX / VOXEL_MIN) ** min(1.0, max(0.0, unit))


def on_mask(menu, name, item):
    menu.log.push("mask", 1 if menu.scene.mask_op(name) else 0)


def on_mask_brush(menu, name, item):
    menu.scene.set_brush("Mask")
    menu.tools.choose(BRUSH)


def on_remesh(menu, name, item):
    done, note = menu.scene.voxel_remesh()
    menu.tools.note = note
    menu.log.push("remesh", 1 if done else 0)


def on_shape(menu, name, item):
    if name in SHAPE_KINDS:
        menu.tools.shape = name


def on_sign(menu, name, item):
    if name in SHAPE_SIGNS:
        menu.tools.sign = name


def on_uniform(menu, name, item):
    menu.tools.uniform = not menu.tools.uniform


def on_single(menu, name, item):
    menu.tools.clay_single = not menu.tools.clay_single


def on_clay(menu, name, item):
    tools = menu.tools
    tools.clay_new = not tools.clay_new
    tools.place = None
    tools.xform = None
    tools.gizmo = False
    tools.note = None


def save_stabilizer(menu):
    if menu.shortcuts is not None:
        menu.shortcuts.prefs.stabilizer = menu.sculpt.stabilize
        menu.shortcuts.prefs.save()


def slide(menu, key, unit):
    if key == "stabilize":
        menu.sculpt.stabilize = stabilizer.unit_length(unit)
        return True
    if key != "voxel":
        return False
    menu.scene.set_voxel(unit_voxel(unit))
    menu.tools.note = None
    return True


HANDLERS = {"maskop": on_mask, "maskbrush": on_mask_brush, "remesh": on_remesh,
            "shape": on_shape, "sign": on_sign, "uniform": on_uniform, "single": on_single,
            "clay": on_clay}
