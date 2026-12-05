from . import look


def on_look(menu, rest, item):
    scene = menu.scene
    kind, _, value = rest.partition(":")
    if kind in ("type", "light", "color"):
        scene.look_set(kind, value)
    elif kind == "fx" and value in look.EFFECT_KEYS:
        scene.look_set(value, not item.on)
    elif kind == "world":
        scene.look_set("world", not item.on)
    elif kind == "step":
        scene.look_step(1 if value == "1" else -1)
    elif kind == "reset":
        scene.look_reset()
    else:
        return
    if menu.note is not None:
        menu.note("look", scene.look_state())


HANDLERS = {"look": on_look}
