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


def on_planes(menu, name, item):
    prefs(menu).mirror_planes = not prefs(menu).mirror_planes
    prefs(menu).save()


def on_nudge(menu, rest, item):
    name, _, direction = rest.partition(":")
    prefs(menu).nudge(name, 1 if direction == "1" else -1)


HANDLERS = {"scset": on_set, "scpick": on_pick, "sccancel": on_cancel,
            "screset": lambda menu, name, item: prefs(menu).reset(),
            "outline": on_outline, "showstatus": on_status, "showplanes": on_planes,
            "plc": on_nudge,
            "plcreset": lambda menu, name, item: prefs(menu).reset_placement(),
            "plcopen": lambda menu, name, item: setattr(menu.tools, "placing",
                                                         not menu.tools.placing)}


def state(menu):
    shortcuts = menu.shortcuts
    return {"shortcuts": dict(shortcuts.prefs.shortcuts), "outline": shortcuts.prefs.outline,
            "status": shortcuts.prefs.status, "planes": shortcuts.prefs.mirror_planes,
            "choosing": menu.tools.choosing,
            "capture": shortcuts.capture, "assigned": shortcuts.assigned,
            "placing": menu.tools.placing, "placement": dict(shortcuts.prefs.placement)}
