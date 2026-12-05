from . import deform_spec

PREFIX = "deform_"


def prop_of(key):
    prop = key[len(PREFIX):] if key.startswith(PREFIX) else None
    return prop if prop in deform_spec.PROPS else None


def slide(menu, key, unit):
    prop = prop_of(key)
    if prop is None:
        return False
    setattr(menu.tools, key, deform_spec.from_unit(prop, unit))
    return True


def toggle_rotation(menu, name, item):
    menu.tools.deform_rotate = not menu.tools.deform_rotate


def toggle_flow(menu, name, item):
    menu.tools.deform_continuous = not menu.tools.deform_continuous


def toggle_normal(menu, name, item):
    menu.tools.deform_normal = not menu.tools.deform_normal


def cycle_falloff(menu, name, item):
    menu.tools.deform_falloff = deform_spec.next_falloff(menu.tools.deform_falloff)


HANDLERS = {"deformrot": toggle_rotation, "deformflow": toggle_flow, "deformnormal": toggle_normal,
            "deformfall": cycle_falloff}
