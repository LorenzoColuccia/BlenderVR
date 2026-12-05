import math
from dataclasses import dataclass

from . import silhouette

BODY = 0.32
TAB_W = 0.044
TAB_H = 0.042
TAB_GAP = 0.003
SEAM = 0.002
WIDTH = BODY + 2.0 * (TAB_W + SEAM)
MIN_HEIGHT = 2.0 * (2.0 * TAB_H + TAB_GAP) + 0.006
ROW = 0.024
GAP = 0.0035
PAD = 0.009
FOOTER = 0.024
CARD_PAD = 0.005
CARD_HEAD = 0.0135
CARD_BOTTOM = 0.005
CARD_GAP = 0.005
TILE_LINE = 0.0084
TILE_TOP = 0.0225
TILE = TILE_TOP + 2.0 * TILE_LINE + 0.003
TILE1 = TILE_TOP + TILE_LINE + 0.003
COLUMNS = 6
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
    lines: int = 1


@dataclass(frozen=True)
class Layout:
    items: tuple
    regions: tuple
    height: float
    border: tuple = ()
    accent: str = "OBJECT"
    shown: int = 0


def cell(key, label, kind="button", on=False, value=0.0, enabled=True, icon=None, weight=1.0,
         lines=1):
    return {"key": key, "label": label, "kind": kind, "on": on, "value": value,
            "enabled": enabled, "icon": icon, "weight": weight, "lines": lines}


def glyph(key, name, on=False, enabled=True, weight=1.0):
    return cell(key, name, "glyph", on=on, enabled=enabled, icon=("glyph", name), weight=weight)


class Rows:
    def __init__(self, x0, x1, y):
        self.x0 = x0
        self.x1 = x1
        self.top = y
        self.y = y
        self.last = None
        self.items = []
        self.regions = []
        self.opened = None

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
        self.last = self.y - height
        self.y -= height + GAP

    def grid(self, cells, height=TILE, columns=COLUMNS):
        for start in range(0, len(cells), columns):
            self.row(cells[start:start + columns], height, columns)

    def card(self, title, tools=()):
        self.close_card()
        start = self.y if self.last is None else self.last - CARD_GAP
        self.opened = (start, self.x0, self.x1)
        inner = self.x1 - CARD_PAD
        x = inner
        for spec, width in reversed(tools):
            fields = {k: v for k, v in spec.items() if k != "weight"}
            rect = (x - width, start - 0.002 - ROW, x, start - 0.002)
            self.items.append(Item(rect=rect, **fields))
            x -= width + GAP
        head = ROW + 0.005 if tools else CARD_HEAD
        height = ROW if tools else head - 0.004
        self.items.append(Item("title:" + title, title,
                               (self.x0 + CARD_PAD, start - 0.002 - height, x, start - 0.002),
                               "title"))
        self.x0 += CARD_PAD
        self.x1 -= CARD_PAD
        self.y = start - head
        self.last = self.y

    def close_card(self):
        if self.opened is None:
            return
        start, self.x0, self.x1 = self.opened
        self.opened = None
        bottom = self.last - CARD_BOTTOM
        self.regions.append(("card", (self.x0, bottom, self.x1, start)))
        self.last = bottom
        self.y = bottom - CARD_GAP

    def end(self):
        self.close_card()

    def bottom(self):
        self.close_card()
        return self.top if self.last is None else self.last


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
        if item.kind not in ("label", "heading", "title") and inside(item.rect, point):
            return item
    return None


def slider_unit(item, x):
    x0, _, x1, _ = item.rect
    return min(1.0, max(0.0, (x - x0) / (x1 - x0)))


def on_panel(border, items, point):
    return silhouette.contains(border, point) or any(
        item.kind == "bigtab" and inside(item.rect, point) for item in items)
