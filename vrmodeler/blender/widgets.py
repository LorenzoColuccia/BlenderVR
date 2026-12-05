import functools
import math

STYLE = {"button": "wcol_regular", "toggle": "wcol_toggle", "slider": "wcol_numslider",
         "tile": "wcol_tool", "tool": "wcol_toolbar_item", "tab": "wcol_tab", "mode": "wcol_radio",
         "glyph": "wcol_regular", "panelhead": "wcol_regular", "ptab": "wcol_tab"}
GLYPH_TINT = {"wrench": (0.36, 0.6, 1.0, 1.0), "object": (0.95, 0.58, 0.22, 1.0),
              "mesh": (0.35, 0.85, 0.6, 1.0), "mask": (0.75, 0.75, 0.8, 1.0),
              "picture": (0.85, 0.45, 0.45, 1.0), "gear": (0.8, 0.8, 0.8, 1.0),
              "look": (0.75, 0.58, 0.95, 1.0)}
MODE_COLORS = {"mode:OBJECT": (0.95, 0.58, 0.22), "mode:SCULPT": (0.36, 0.6, 1.0),
               "mode:EDIT": (0.35, 0.85, 0.6)}
MODE_ACTIVE = 0.7
MODE_IDLE = 0.38
CORNER_STEPS = 4
HOVER_LIFT = 0.06
DISABLED_FADE = 0.45
OUTLINE = 0.0007


def lighten(color, amount):
    return tuple(min(1.0, c + amount) for c in color[:3]) + (color[3],)


def faded(color, factor):
    return color[:3] + (color[3] * factor,)


@functools.lru_cache(maxsize=8192)
def rounded(rect, radius):
    x0, y0, x1, y1 = rect
    radius = max(0.0, min(radius, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
    ring = []
    for cx, cy, start in ((x1 - radius, y1 - radius, 0.0), (x0 + radius, y1 - radius, 90.0),
                          (x0 + radius, y0 + radius, 180.0), (x1 - radius, y0 + radius, 270.0)):
        for step in range(CORNER_STEPS + 1):
            angle = math.radians(start + 90.0 * step / CORNER_STEPS)
            ring.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    center = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    tris = []
    for index, point in enumerate(ring):
        tris += [center, point, ring[(index + 1) % len(ring)]]
    return tuple(tris)


def shrink(rect, amount):
    return (rect[0] + amount, rect[1] + amount, rect[2] - amount, rect[3] - amount)


def embossed(item):
    return item.kind != "glyph" or item.key.startswith("smode:")


def mode_inner(item):
    scale = MODE_ACTIVE if item.on else MODE_IDLE
    return tuple(c * scale for c in MODE_COLORS[item.key]) + (1.0,)


def widget(item, hover, palette):
    if item.kind in ("label", "heading"):
        return [], None
    style = palette["widgets"][STYLE.get(item.kind, "wcol_regular")]
    height = item.rect[3] - item.rect[1]
    radius = style["roundness"] * height * 0.5
    if item.kind == "panelhead":
        inner = palette["regions"]["panelhead"]
    elif item.kind == "mode" and item.key in MODE_COLORS:
        inner = mode_inner(item)
    elif item.on and item.kind != "slider" and embossed(item):
        inner = style["inner_sel"]
    else:
        inner = style["inner"]
    if item.key == hover and item.enabled:
        inner = lighten(inner, HOVER_LIFT)
    shapes = []
    if embossed(item) or item.key == hover:
        if not item.enabled:
            inner = faded(inner, DISABLED_FADE)
        shapes.append((rounded(item.rect, radius), style["outline"]))
        shapes.append((rounded(shrink(item.rect, OUTLINE), radius), inner))
    if item.kind == "slider" and item.enabled and item.value > 0.0:
        x0, y0, x1, y1 = shrink(item.rect, OUTLINE)
        fill = (x0, y0, x0 + (x1 - x0) * min(1.0, item.value), y1)
        shapes.append((rounded(fill, min(radius, (fill[2] - fill[0]) / 2.0)), style["item"]))
    text = style["text_sel"] if item.on and embossed(item) else style["text"]
    if not item.enabled:
        text = faded(text, DISABLED_FADE * 0.6)
    elif item.key.startswith("mshow:") and not item.on:
        text = faded(text, DISABLED_FADE)
    return shapes, text


def align(item):
    if item.kind in ("heading", "panelhead") or item.key == "status":
        return "left"
    return "right" if item.key == "fps" else "center"
