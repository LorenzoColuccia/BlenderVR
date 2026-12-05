import functools

from ..core import silhouette
from . import widgets
from .gpu_draw import flat

STROKE = 0.0015
SHADE = 0.55


@functools.lru_cache(maxsize=16)
def fill(border):
    return tuple(silhouette.triangulate(list(border)))


@functools.lru_cache(maxsize=16)
def edge(border):
    return tuple(silhouette.stroke(list(border), STROKE))


def body(data, palette, accent):
    border = tuple(data.get("border") or ())
    shapes = []
    if border:
        shapes.append((fill(border), palette["regions"]["panel"]))
        shapes.append((edge(border), widgets.ACCENT[accent][0]))
    for name, rect in data.get("regions", ()):
        if name == "card":
            shapes.append((widgets.rounded(rect, widgets.CARD_RADIUS), palette["regions"]["card"]))
        elif name == "panel" and not border:
            shapes.append((flat(rect), palette["regions"]["panel"]))
    return shapes


def back(data, palette):
    base = palette["regions"]["panel"]
    shade = tuple(c * SHADE for c in base[:3]) + (1.0,)
    border = tuple(data.get("border") or ())
    if border:
        return [(fill(border), shade)]
    return [(flat(rect), shade) for name, rect in data.get("regions", ()) if name == "panel"]
