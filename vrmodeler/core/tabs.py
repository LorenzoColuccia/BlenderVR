from dataclasses import dataclass

from . import silhouette
from .panel import BODY, MIN_HEIGHT, SEAM, TAB_GAP, TAB_H, TAB_W, WIDTH, Item
from .toolstate import COLLECTION, UTILITIES

MODES = (("OBJECT", "Object"), ("SCULPT", "Sculpt"))
UTILITY_GLYPHS = {"Images": "picture", "Modifiers": "wrench", "Look": "look", "Settings": "gear"}
MODE_GLYPHS = {"OBJECT": "mode_object", "EDIT": "mode_edit", "SCULPT": "mode_sculpt"}
RADIUS_BODY = 0.011
RADIUS_TAB = 0.008
RADIUS_FILLET = 0.005
BOTTOM_GROUP = 2
STOCK = len(UTILITIES)
MIN_SLOTS = 5
COLOR_TAGS = ("01", "02", "03", "04", "05", "06", "07", "08")


@dataclass(frozen=True)
class Rail:
    entries: tuple
    shown: int = 0


def need(count):
    return count * TAB_H + (count - 2) * TAB_GAP + 0.006


def collection_glyph(color):
    tag = str(color or "")[-2:]
    return "collection_" + tag if str(color).startswith("COLOR_") and tag in COLOR_TAGS \
        else "collection"


def utility_entry(name):
    return ("ptab:" + name, name, UTILITY_GLYPHS[name], False)


def plan(state, base=MIN_HEIGHT):
    found = list(state.get("collections") or ())
    room = max(MIN_SLOTS, int((base - MIN_HEIGHT) / (TAB_H + TAB_GAP) + 1e-6))
    overflow = len(found) + 1 > room
    shown = room - 2 if overflow else len(found)
    start = int(state.get("window") or 0) % len(found) if overflow else 0
    seen = [found[(start + i) % len(found)] for i in range(shown)]
    entries = [utility_entry(name) for name in UTILITIES[:-BOTTOM_GROUP]]
    entries += [("coll:" + c["name"], c["name"], collection_glyph(c.get("color")), False)
                for c in seen]
    if overflow:
        entries.append(("collmore", "More collections", "down", True))
    entries.append(("collnew", "New collection", "plus", True))
    entries += [utility_entry(name) for name in UTILITIES[-BOTTOM_GROUP:]]
    return Rail(tuple(entries), shown)


def top_of(side, index, height, total=STOCK):
    if side == "L" or index < total - BOTTOM_GROUP:
        return -index * (TAB_H + TAB_GAP)
    behind = total - index
    return -(height - behind * TAB_H - (behind - 1) * TAB_GAP)


def rect_of(side, index, height, total=STOCK):
    top = top_of(side, index, height, total)
    if side == "L":
        x0 = -WIDTH / 2.0
    else:
        x0 = BODY / 2.0 + SEAM
    return (x0, top - TAB_H, x0 + TAB_W, top)


def open_key(state):
    page = state.get("page")
    if page in UTILITIES:
        return "ptab:" + page
    if page == COLLECTION:
        return "coll:" + str(state.get("collection"))
    return None


def open_tab(state, rail=None):
    rail = rail or plan(state)
    key = open_key(state)
    names = [entry[0] for entry in rail.entries]
    if key in names:
        return "R", names.index(key)
    if key is not None and "collmore" in names:
        return "R", names.index("collmore")
    keys = [key for key, _ in MODES]
    mode = state.get("mode")
    return "L", keys.index(mode) if mode in keys else 0


def items(state, height, rail=None):
    rail = rail or plan(state)
    side, index = open_tab(state, rail)
    can_edit = bool(state.get("can_edit"))
    mode = state.get("mode") or "OBJECT"
    out = []
    for i, (key, label) in enumerate(MODES):
        out.append(Item("mode:" + key, label, rect_of("L", i, height), "bigtab", on=key == mode,
                        value=float((side, index) == ("L", i)), enabled=key == "OBJECT" or can_edit,
                        icon=("glyph", MODE_GLYPHS[key])))
    total = len(rail.entries)
    for i, (key, label, glyph_name, _) in enumerate(rail.entries):
        merged = float((side, index) == ("R", i))
        out.append(Item(key, label, rect_of("R", i, height, total), "bigtab",
                        on=bool(merged), value=merged, icon=("glyph", glyph_name)))
    return out


def corners(side, index, height, total=STOCK):
    left, right = -BODY / 2.0, BODY / 2.0
    top, bottom = 0.0, -height
    x0, low, x1, high = rect_of(side, index, height, total)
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


def border(state, height, rail=None):
    rail = rail or plan(state)
    side, index = open_tab(state, rail)
    return tuple(silhouette.rounded_path(corners(side, index, height, len(rail.entries))))
