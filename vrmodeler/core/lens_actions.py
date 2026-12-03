from . import lens


def on_lens(menu, rest, item):
    if menu.shortcuts is None or rest not in lens.SIZE_KEYS:
        return
    prefs = menu.shortcuts.prefs
    prefs.lens = rest
    prefs.save()
    if menu.note is not None:
        menu.note("lens", {"size": rest})


HANDLERS = {"lens": on_lens}
