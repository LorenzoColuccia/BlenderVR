from . import brush_distance, volume_prefs


def prefs(menu):
    return menu.shortcuts.prefs


def on_set(menu, key, item):
    menu.tools.choosing = key


def on_pick(menu, action, item):
    choosing = menu.tools.choosing
    menu.tools.choosing = None
    if choosing == "*":
        menu.shortcuts.capture = action
    elif choosing:
        prefs(menu).assign(choosing, action)
        menu.shortcuts.assigned = choosing


def on_cancel(menu, name, item):
    menu.tools.choosing = None
    menu.shortcuts.capture = None


def on_outline(menu, name, item):
    prefs(menu).outline = name
    prefs(menu).save()


def on_status(menu, name, item):
    prefs(menu).status = not prefs(menu).status
    menu.show_status = prefs(menu).status
    prefs(menu).save()


def on_hints(menu, name, item):
    prefs(menu).hints = not prefs(menu).hints
    prefs(menu).save()


def on_axes(menu, name, item):
    prefs(menu).mirror_axes = not prefs(menu).mirror_axes
    prefs(menu).save()


def on_halo(menu, name, item):
    prefs(menu).mirror_halo = not prefs(menu).mirror_halo
    prefs(menu).save()


def on_distance(menu, rest, item):
    saved = prefs(menu)
    saved.brush_distance = brush_distance.nudge(saved.brush_distance, 1 if rest == "1" else -1)
    menu.tools.brush_distance = saved.brush_distance
    saved.save()


def on_volume(menu, rest, item):
    saved = prefs(menu)
    saved.volume = volume_prefs.toggled(saved.volume)
    menu.tools.object_volume = saved.volume["on"]
    saved.save()


def on_cell(menu, rest, item):
    saved = prefs(menu)
    saved.volume = volume_prefs.nudged(saved.volume, 1 if rest == "1" else -1)
    menu.tools.volume_cell = saved.volume["cell"]
    saved.save()


def on_nudge(menu, rest, item):
    name, _, direction = rest.partition(":")
    prefs(menu).nudge(name, 1 if direction == "1" else -1)


def on_start(menu, rest, item):
    name, _, direction = rest.partition(":")
    prefs(menu).nudge_start(name, 1 if direction == "1" else -1)
    menu.shortcuts.run("home", "right")


HANDLERS = {"bd": on_distance, "sv": on_start, "svgo": lambda menu, name, item: menu.shortcuts.run("home", "right"),
            "scset": on_set, "scpick": on_pick, "sccancel": on_cancel,
            "screset": lambda menu, name, item: prefs(menu).reset(),
            "outline": on_outline, "showstatus": on_status, "showhints": on_hints, "showaxes": on_axes, "showhalo": on_halo,
            "plc": on_nudge, "ov": on_volume, "vc": on_cell,
            "plcreset": lambda menu, name, item: prefs(menu).reset_placement(),
            "plcopen": lambda menu, name, item: setattr(menu.tools, "placing",
                                                         not menu.tools.placing)}


def state(menu):
    shortcuts = menu.shortcuts
    return {"shortcuts": dict(shortcuts.prefs.shortcuts), "outline": shortcuts.prefs.outline,
            "status": shortcuts.prefs.status, "hints": shortcuts.prefs.hints, "axes": shortcuts.prefs.mirror_axes,
            "halo": shortcuts.prefs.mirror_halo, "distance": shortcuts.prefs.brush_distance,
            "volume": dict(shortcuts.prefs.volume),
            "choosing": menu.tools.choosing,
            "capture": shortcuts.capture, "assigned": shortcuts.assigned,
            "placing": menu.tools.placing, "placement": dict(shortcuts.prefs.placement),
            "start": dict(shortcuts.prefs.start)}
