from . import mathx, metro_spec


def last_text(rulers):
    if not rulers:
        return None
    return "Last: " + metro_spec.length_text(mathx.distance(rulers[-1]["a"], rulers[-1]["b"]))


def remove_last(menu, name, item):
    if menu.tools.rulers:
        menu.tools.rulers.pop()


def clear(menu, name, item):
    menu.tools.rulers.clear()


HANDLERS = {"metroback": remove_last, "metroclear": clear}
