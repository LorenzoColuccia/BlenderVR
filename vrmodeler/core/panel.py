import math
from dataclasses import dataclass

WIDTH = 0.24
ROW = 0.026
GAP = 0.004
PAD = 0.008
COLUMNS = 3
FAVORITES = ("Draw", "Clay", "Clay Strips", "Clay Thumb", "Smooth", "Grab", "Snake Hook",
             "Flatten/Contrast", "Pinch/Magnify", "Inflate/Deflate", "Crease Polish", "Mask")
MIN_RADIUS = 0.005
MAX_RADIUS = 0.3
AXES = "XYZ"


@dataclass(frozen=True)
class Item:
    key: str
    label: str
    rect: tuple
    kind: str = "button"
    on: bool = False
    value: float = 0.0
    enabled: bool = True


def cell(key, label, kind="button", on=False, value=0.0, enabled=True):
    return {"key": key, "label": label, "kind": kind, "on": on, "value": value, "enabled": enabled}


class Rows:
    def __init__(self):
        self.items = []
        self.y = -PAD

    def row(self, cells, height=ROW):
        width = (WIDTH - 2.0 * PAD - GAP * (len(cells) - 1)) / len(cells)
        x = -WIDTH / 2.0 + PAD
        for spec in cells:
            self.items.append(Item(rect=(x, self.y - height, x + width, self.y), **spec))
            x += width + GAP
        self.y -= height + GAP

    def height(self):
        return -self.y - GAP + PAD


def radius_unit(radius):
    radius = min(MAX_RADIUS, max(MIN_RADIUS, radius))
    return math.log(radius / MIN_RADIUS) / math.log(MAX_RADIUS / MIN_RADIUS)


def unit_radius(unit):
    unit = min(1.0, max(0.0, unit))
    return MIN_RADIUS * (MAX_RADIUS / MIN_RADIUS) ** unit


def sculpt_rows(rows, state):
    brush = state.get("brush") or "-"
    rows.row([cell("title", brush, "label")])
    for start in range(0, len(FAVORITES), COLUMNS):
        rows.row([cell("brush:" + name, name, on=name == brush)
                  for name in FAVORITES[start:start + COLUMNS]])
    radius = state.get("radius", MIN_RADIUS)
    rows.row([cell("radius", f"Radius {radius * 100.0:.1f} cm", "slider",
                   value=radius_unit(radius))])
    strength = state.get("strength")
    rows.row([cell("strength", "Strength" if strength is None else f"Strength {strength:.2f}",
                   "slider", value=strength or 0.0, enabled=strength is not None)])
    direction = state.get("direction")
    mirror = state.get("mirror")
    toggles = [cell("direction", (direction or "-").replace("_", " ").title(),
                    enabled=direction is not None)]
    for index, axis in enumerate(AXES):
        toggles.append(cell("mirror:" + axis, axis, "toggle", on=bool(mirror and mirror[index]),
                            enabled=mirror is not None))
    rows.row(toggles)
    rows.row([cell("mode", "Object mode")])


def layout(state):
    rows = Rows()
    if state.get("mode") == "SCULPT":
        sculpt_rows(rows, state)
    else:
        rows.row([cell("title", "Object mode", "label")])
        rows.row([cell("mode", "Sculpt mode", enabled=bool(state.get("can_sculpt")))])
    rows.row([cell("info", f"{state.get('fps', 0.0):.0f} fps", "label")], height=ROW * 0.7)
    return rows.items, rows.height()


def inside(rect, point):
    return rect[0] <= point[0] <= rect[2] and rect[1] <= point[1] <= rect[3]


def hit(items, point):
    for item in items:
        if item.kind != "label" and inside(item.rect, point):
            return item
    return None


def slider_unit(item, x):
    x0, _, x1, _ = item.rect
    return min(1.0, max(0.0, (x - x0) / (x1 - x0)))


def on_panel(height, point):
    return abs(point[0]) <= WIDTH / 2.0 and -height <= point[1] <= 0.0
