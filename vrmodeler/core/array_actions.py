from . import array_spec
from .collection_actions import object_step

NEED_OBJECT = "Array needs Object Mode"
PREFIX = "arr:"
LABELS = {"apply": "Apply Array", "remove": "Remove Array", "flip": "Array Direction"}


def info(menu):
    return menu.last_state.get("array")


def slider_prop(key):
    prop = key[len(PREFIX):] if key.startswith(PREFIX) else None
    return prop if prop in array_spec.PROPS else None


def request(menu, name):
    scene = menu.scene
    action, _, argument = name.partition(":")
    current = info(menu) or {}
    if name in dict(array_spec.MODES):
        return scene.array_start(name), "Array " + dict(array_spec.MODES)[name]
    if action == "axis" and argument in ("0", "1", "2"):
        return scene.array_set("axis", int(argument)), "Array Axis"
    if name == "flip":
        return scene.array_set("sign", -current.get("sign", 1)), LABELS[name]
    if name == "apply":
        return scene.array_apply(), LABELS[name]
    if name == "remove":
        return scene.array_remove(), LABELS[name]
    return (False, None), None


def on_array(menu, name, item):
    if menu.scene.current_mode() != "OBJECT":
        menu.tools.array_note = NEED_OBJECT
        return
    (done, text), label = request(menu, name)
    menu.tools.array_note = text
    if label is not None:
        object_step(menu, done, label)


def begin(menu, key):
    if slider_prop(key) is None or info(menu) is None:
        return None
    return ("array", dict(menu.scene.array_state() or {}))


def slide(menu, key, unit):
    prop = slider_prop(key)
    if prop is None:
        return False
    current = info(menu)
    if current is not None:
        menu.scene.array_set(prop, array_spec.from_unit(prop, unit, current.get("size", 1.0)))
    return True


def finish(menu, start):
    after = menu.scene.array_state()
    if after is not None and after != start[1]:
        object_step(menu, True, "Array")


HANDLERS = {"arr": on_array}
