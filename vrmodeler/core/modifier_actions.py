from . import modifiers
from .collection_actions import object_step


def entry(menu, index):
    entries = menu.last_state.get("modifiers") or []
    index = int(index)
    return entries[index] if 0 <= index < len(entries) else None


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


def param_for(menu, key):
    _, _, rest = key.partition(":")
    index, _, prop = rest.partition(":")
    found = entry(menu, index)
    if found is None:
        return None, None
    spec = next((p for p in modifiers.params(found["type"]) if p.prop == prop), None)
    return found["name"], spec


def begin(menu, key):
    if key.startswith("mset:"):
        name, spec = param_for(menu, key)
        if spec is not None:
            return (name, spec.prop, menu.scene.modifier_get(name, spec.prop))
    return None


def slide(menu, key, unit):
    if key.startswith("mset:"):
        name, spec = param_for(menu, key)
        if spec is not None:
            menu.scene.modifier_set(name, spec.prop, modifiers.from_unit(spec, unit))


def finish(menu, start):
    name, prop, before = start
    after = menu.scene.modifier_get(name, prop)
    if after != before:
        menu.log.push_values([(name, prop, before)], [(name, prop, after)])


HANDLERS = {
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
