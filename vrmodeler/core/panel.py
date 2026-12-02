import math
from dataclasses import dataclass

WIDTH = 0.34
ROW = 0.024
TILE = 0.044
GAP = 0.003
PAD = 0.006
HEADER = 0.028
TOOL = 0.032
FOOTER = 0.018
COLUMNS = 5
MIN_RADIUS = 0.005
MAX_RADIUS = 0.3


@dataclass(frozen=True)
class Item:
    key: str
    label: str
    rect: tuple
    kind: str = "button"
    on: bool = False
    value: float = 0.0
    enabled: bool = True
    icon: tuple = None


@dataclass(frozen=True)
class Layout:
    items: tuple
    regions: tuple
    height: float


def cell(key, label, kind="button", on=False, value=0.0, enabled=True, icon=None, weight=1.0):
    return {"key": key, "label": label, "kind": kind, "on": on, "value": value,
            "enabled": enabled, "icon": icon, "weight": weight}


def glyph(key, name, on=False, enabled=True, weight=1.0):
    return cell(key, name, "glyph", on=on, enabled=enabled, icon=("glyph", name), weight=weight)


class Rows:
    def __init__(self, x0, x1, y):
        self.x0 = x0
        self.x1 = x1
        self.top = y
        self.y = y
        self.items = []

    def row(self, cells, height=ROW, columns=None):
        weights = [spec.get("weight", 1.0) for spec in cells]
        total = max(columns or 0, sum(weights))
        unit = (self.x1 - self.x0 - GAP * (max(columns or 0, len(cells)) - 1)) / total
        x = self.x0
        for spec, weight in zip(cells, weights):
            width = unit * weight
            fields = {k: v for k, v in spec.items() if k != "weight"}
            self.items.append(Item(rect=(x, self.y - height, x + width, self.y), **fields))
            x += width + GAP
        self.y -= height + GAP

    def grid(self, cells, height=TILE, columns=COLUMNS):
        for start in range(0, len(cells), columns):
            self.row(cells[start:start + columns], height, columns)

    def bottom(self):
        return self.y + GAP if self.y != self.top else self.y


def radius_unit(radius):
    radius = min(MAX_RADIUS, max(MIN_RADIUS, radius))
    return math.log(radius / MIN_RADIUS) / math.log(MAX_RADIUS / MIN_RADIUS)


def unit_radius(unit):
    unit = min(1.0, max(0.0, unit))
    return MIN_RADIUS * (MAX_RADIUS / MIN_RADIUS) ** unit


def inside(rect, point):
    return rect[0] <= point[0] <= rect[2] and rect[1] <= point[1] <= rect[3]


def hit(items, point):
    for item in items:
        if item.kind not in ("label", "heading") and inside(item.rect, point):
            return item
    return None


def slider_unit(item, x):
    x0, _, x1, _ = item.rect
    return min(1.0, max(0.0, (x - x0) / (x1 - x0)))


def on_panel(height, point):
    return abs(point[0]) <= WIDTH / 2.0 and -height <= point[1] <= 0.0
