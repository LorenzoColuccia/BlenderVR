from . import (
    array_actions,
    boolean_actions,
    collection_actions,
    color_actions,
    deform_actions,
    dyntopo_actions,
    file_actions,
    image_actions,
    lens_actions,
    look_actions,
    mathx,
    metro_actions,
    modifier_actions,
    multires_actions,
    sculpt_actions,
    settings_actions,
)
from .collection_actions import object_step
from .pages import AXES
from .panel import unit_radius
from .toolstate import BRUSH

DROP_DISTANCE = 0.45
DROP_SIZE = 0.2


def drop(menu):
    head = menu.head
    forward = mathx.pose_forward(head)
    flat = mathx.normalize((forward[0], forward[1], 0.0)) if abs(forward[2]) < 0.99 else forward
    return mathx.add(head[0], mathx.mul(flat, DROP_DISTANCE * menu.scale)), DROP_SIZE * menu.scale


def on_brush(menu, name, item):
    menu.scene.set_brush(name)
    menu.tools.choose(BRUSH)


def on_mode(menu, name, item):
    menu.tools.utility = None
    if not item.on:
        menu.log.push("mode", int(bool(menu.scene.set_mode(name))))
        menu.tools.sync(name)


def on_add(menu, name, item):
    location, size = drop(menu)
    object_step(menu, menu.scene.add_primitive(name, location, size), "Add " + item.label)


def on_edit(kind):
    def handler(menu, name, item):
        call = menu.scene.edit_select_all if kind == "select" else menu.scene.edit_op
        menu.log.push("edit", 1 if call(name) else 0)
    return handler


HANDLERS = {
    "brush": on_brush,
    "tool": lambda menu, name, item: menu.tools.choose(name),
    "ptab": lambda menu, name, item: menu.tools.open_page(name),
    "cat": lambda menu, name, item: setattr(menu.tools, "tab", name),
    "brushes": lambda menu, name, item: setattr(menu.tools, "expanded", name == "all"),
    "direction": lambda menu, name, item: menu.scene.flip_direction(),
    "mirror": lambda menu, name, item: menu.scene.set_mirror(AXES.index(name), not item.on),
    "mode": on_mode,
    "smode": lambda menu, name, item: menu.scene.set_select_mode(int(name)),
    "extend": lambda menu, name, item: setattr(menu.tools, "extend", not menu.tools.extend),
    "select": on_edit("select"),
    "op": on_edit("op"),
    "add": on_add,
    "obj": lambda menu, name, item: object_step(menu, menu.scene.object_op(name), item.label),
    "bool": lambda menu, name, item: boolean_actions.run(menu.scene, menu.log, menu.tools, name),
}
HANDLERS["close"] = lambda menu, name, item: menu.dismiss()
HANDLERS.update(array_actions.HANDLERS)
HANDLERS.update(collection_actions.HANDLERS)
HANDLERS.update(color_actions.HANDLERS)
HANDLERS.update(multires_actions.HANDLERS)
HANDLERS.update(dyntopo_actions.HANDLERS)
HANDLERS.update(deform_actions.HANDLERS)
HANDLERS.update(file_actions.HANDLERS)
HANDLERS.update(modifier_actions.HANDLERS)
HANDLERS.update(image_actions.HANDLERS)
HANDLERS.update(lens_actions.HANDLERS)
HANDLERS.update(look_actions.HANDLERS)
HANDLERS.update(metro_actions.HANDLERS)
HANDLERS.update(settings_actions.HANDLERS)
HANDLERS.update(sculpt_actions.HANDLERS)


def act(menu, item):
    kind, _, name = item.key.partition(":")
    handler = HANDLERS.get(kind)
    if handler is not None:
        handler(menu, name, item)


def begin_slide(menu, key):
    if key == "stabilize":
        return ("stabilize",)
    return array_actions.begin(menu, key) or modifier_actions.begin(menu, key)


def slide(menu, key, unit):
    if (sculpt_actions.slide(menu, key, unit) or array_actions.slide(menu, key, unit)
            or deform_actions.slide(menu, key, unit) or color_actions.slide(menu, key, unit)
            or dyntopo_actions.slide(menu, key, unit)):
        return
    if key == "radius":
        menu.sculpt.radius = unit_radius(unit)
    elif key == "strength":
        menu.scene.set_strength(unit)
    elif key == "segments":
        menu.tools.segments = 1 + int(round(unit * 7.0))
    else:
        modifier_actions.slide(menu, key, unit)


def end_slide(menu, start):
    if start is None:
        return
    if start == ("stabilize",):
        sculpt_actions.save_stabilizer(menu)
    elif len(start) == 2:
        array_actions.finish(menu, start)
    else:
        modifier_actions.finish(menu, start)
