from . import silhouette
from .panel import BODY, SEAM, TAB_GAP, TAB_H, TAB_W, WIDTH, Item
from .toolstate import UTILITIES

MODES = (("OBJECT", "Object"), ("EDIT", "Edit"), ("SCULPT", "Sculpt"))
UTILITY_GLYPHS = {"Images": "picture", "Modifiers": "wrench", "Look": "look", "Settings": "gear"}
MODE_GLYPHS = {"OBJECT": "mode_object", "EDIT": "mode_edit", "SCULPT": "mode_sculpt"}
RADIUS_BODY = 0.011
RADIUS_TAB = 0.008
RADIUS_FILLET = 0.005
BOTTOM_GROUP = 2


def top_of(side, index, height):
    if side == "L" or index < BOTTOM_GROUP:
        return -index * (TAB_H + TAB_GAP)
    behind = len(UTILITIES) - index
    return -(height - behind * TAB_H - (behind - 1) * TAB_GAP)


def rect_of(side, index, height):
    top = top_of(side, index, height)
    if side == "L":
        x0 = -WIDTH / 2.0
    else:
        x0 = BODY / 2.0 + SEAM
    return (x0, top - TAB_H, x0 + TAB_W, top)


def open_tab(state):
    page = state.get("page")
    if page in UTILITIES:
        return "R", UTILITIES.index(page)
    keys = [key for key, _ in MODES]
    return "L", keys.index(state.get("mode") or "OBJECT")


def items(state, height):
    side, index = open_tab(state)
    can_edit = bool(state.get("can_edit"))
    mode = state.get("mode") or "OBJECT"
    out = []
    for i, (key, label) in enumerate(MODES):
        out.append(Item("mode:" + key, label, rect_of("L", i, height), "bigtab", on=key == mode,
                        value=float((side, index) == ("L", i)), enabled=key == "OBJECT" or can_edit,
                        icon=("glyph", MODE_GLYPHS[key])))
    for i, name in enumerate(UTILITIES):
        out.append(Item("ptab:" + name, name, rect_of("R", i, height), "bigtab",
                        on=state.get("page") == name, value=float((side, index) == ("R", i)),
                        icon=("glyph", UTILITY_GLYPHS[name])))
    return out


def corners(side, index, height):
    left, right = -BODY / 2.0, BODY / 2.0
    top, bottom = 0.0, -height
    x0, low, x1, high = rect_of(side, index, height)
    edge = x0 if side == "L" else x1
    inner = left if side == "L" else right
    far = right if side == "L" else left
    body = RADIUS_BODY
    start = (edge, high, RADIUS_TAB)
    end = (edge, low, RADIUS_TAB)
    if abs(high - top) < 1e-9:
        points = [(edge, top, RADIUS_TAB), (far, top, body), (far, bottom, body),
                  (inner, bottom, body), (inner, low, RADIUS_FILLET), end]
    elif abs(low - bottom) < 1e-9:
        points = [(inner, top, body), (far, top, body), (far, bottom, body),
                  (edge, bottom, RADIUS_TAB), start, (inner, high, RADIUS_FILLET)]
    else:
        points = [(inner, top, body), (far, top, body), (far, bottom, body),
                  (inner, bottom, body), (inner, low, RADIUS_FILLET), end, start,
                  (inner, high, RADIUS_FILLET)]
    return points


def border(state, height):
    side, index = open_tab(state)
    return tuple(silhouette.rounded_path(corners(side, index, height)))
