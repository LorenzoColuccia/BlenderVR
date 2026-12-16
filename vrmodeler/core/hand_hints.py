from . import mathx, multires_actions, wrist
from .shortcuts import ACTIONS, INPUTS

LABELS = dict(ACTIONS)
NAMES = dict(INPUTS)
ORDER = ("right:a", "right:b", "right:stick_click", "left:a", "left:b", "left:stick_click")
SCULPT_ONLY = ("stabilizer", "lens") + tuple(multires_actions.SHORTCUTS)
GIZMO = {False: "Show gizmo (local)", "local": "Gizmo: global", "global": "Hide gizmo"}
NOTHING = "-"
LIFT = 0.07


def describe(action, mode, tools, pinned):
    if action == "none":
        return NOTHING
    if action == "gizmo":
        return GIZMO[tools.gizmo] if mode == "OBJECT" else NOTHING
    if action == "panel":
        return "Close menu" if pinned else "Menu (hold)"
    if action in SCULPT_ONLY and mode != "SCULPT":
        return NOTHING
    return LABELS[action]


def lines(shortcuts, mode, tools, pinned):
    return [(NAMES[key], describe(shortcuts.get(key, "none"), mode, tools, pinned)) for key in ORDER]


def pose(anchor, head, scale):
    rot = wrist.billboard(anchor, head)
    return (mathx.add(anchor, mathx.mul(mathx.q_rotate(rot, (0.0, 1.0, 0.0)), LIFT * scale)), rot, scale)
