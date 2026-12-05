from dataclasses import dataclass


@dataclass
class Grip:
    handle: tuple
    axis: tuple
    items: list
    pivot: tuple
    plane: tuple
    up: tuple
    anchor: object = None
    last: object = None
    target: object = None
    angle: float = 0.0


SPACES = ("local", "global")


def toggle(scene, tools, space=None):
    if scene.current_mode() != "OBJECT":
        return False
    if space is None:
        order = (False,) + SPACES
        space = order[(order.index(tools.gizmo) + 1) % len(order)]
    tools.gizmo = False if tools.gizmo == space else space
    tools.xform_note = None
    if tools.gizmo:
        tools.xform = tools.place = None
        tools.xform_note = None if scene.selected() else "Select an object first"
    return True
