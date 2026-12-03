from . import (
    boolean_actions,
    collection_actions,
    image_actions,
    lens_actions,
    look_actions,
    mathx,
    modifiers,
    sculpt_actions,
    settings_actions,
)
from .pages import AXES
from .panel import unit_radius
from .toolstate import BRUSH

DROP_DISTANCE = 0.45
DROP_SIZE = 0.2


def entry(menu, index):
    entries = menu.last_state.get("modifiers") or []
    index = int(index)
    return entries[index] if 0 <= index < len(entries) else None


def object_step(menu, done, label):
    if done and menu.scene.undo_push(label):
        menu.log.push("object", 1)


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


def on_madd(menu, name, item):
    if not name:
        menu.tools.adding = True
        return
    menu.tools.adding = False
    added = menu.scene.modifier_add(name)
    if added:
        menu.tools.open_mod = added
    object_step(menu, bool(added), "Add Modifier")


def on_mopen(menu, index, item):
    found = entry(menu, index)
    if found is not None:
        same = menu.tools.open_mod == found["name"]
        menu.tools.open_mod = None if same else found["name"]


def modifier_call(action, label):
    def handler(menu, index, item):
        found = entry(menu, index)
        if found is not None:
            object_step(menu, action(menu.scene, found["name"]), label)
    return handler


def set_value(menu, name, prop, before, after):
    menu.scene.modifier_set(name, prop, after)
    menu.log.push_values([(name, prop, before)], [(name, prop, after)])


def on_mshow(menu, index, item):
    found = entry(menu, index)
    if found is not None:
        set_value(menu, found["name"], "show_viewport", item.on, not item.on)


def on_mset(menu, rest, item):
    index, _, prop = rest.partition(":")
    found = entry(menu, index)
    if found is not None and item.kind == "toggle":
        set_value(menu, found["name"], prop, item.on, not item.on)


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
    "madd": on_madd,
    "mcancel": lambda menu, name, item: setattr(menu.tools, "adding", False),
    "mopen": on_mopen,
    "mshow": on_mshow,
    "mup": modifier_call(lambda scene, name: scene.modifier_move(name, -1), "Move Modifier"),
    "mdown": modifier_call(lambda scene, name: scene.modifier_move(name, 1), "Move Modifier"),
    "mapply": modifier_call(lambda scene, name: scene.modifier_apply(name), "Apply Modifier"),
    "mdel": modifier_call(lambda scene, name: scene.modifier_remove(name), "Remove Modifier"),
    "mset": on_mset,
}
HANDLERS["close"] = lambda menu, name, item: menu.dismiss()
HANDLERS.update(collection_actions.HANDLERS)
HANDLERS.update(image_actions.HANDLERS)
HANDLERS.update(lens_actions.HANDLERS)
HANDLERS.update(look_actions.HANDLERS)
HANDLERS.update(settings_actions.HANDLERS)
HANDLERS.update(sculpt_actions.HANDLERS)


def act(menu, item):
    kind, _, name = item.key.partition(":")
    handler = HANDLERS.get(kind)
    if handler is not None:
        handler(menu, name, item)


def param_for(menu, key):
    _, _, rest = key.partition(":")
    index, _, prop = rest.partition(":")
    found = entry(menu, index)
    if found is None:
        return None, None
    spec = next((p for p in modifiers.params(found["type"]) if p.prop == prop), None)
    return found["name"], spec


def begin_slide(menu, key):
    if key == "stabilize":
        return ("stabilize",)
    if key.startswith("mset:"):
        name, spec = param_for(menu, key)
        if spec is not None:
            return (name, spec.prop, menu.scene.modifier_get(name, spec.prop))
    return None


def slide(menu, key, unit):
    if sculpt_actions.slide(menu, key, unit):
        return
    if key == "radius":
        menu.sculpt.radius = unit_radius(unit)
    elif key == "strength":
        menu.scene.set_strength(unit)
    elif key == "segments":
        menu.tools.segments = 1 + int(round(unit * 7.0))
    elif key.startswith("mset:"):
        name, spec = param_for(menu, key)
        if spec is not None:
            menu.scene.modifier_set(name, spec.prop, modifiers.from_unit(spec, unit))


def end_slide(menu, start):
    if start is None:
        return
    if start == ("stabilize",):
        sculpt_actions.save_stabilizer(menu)
        return
    name, prop, before = start
    after = menu.scene.modifier_get(name, prop)
    if after != before:
        menu.log.push_values([(name, prop, before)], [(name, prop, after)])
