import functools
import math

STYLE = {"button": "wcol_regular", "toggle": "wcol_toggle", "slider": "wcol_numslider",
         "tile": "wcol_tool", "glyph": "wcol_regular", "panelhead": "wcol_regular",
         "field": "wcol_regular"}
GLYPH_TINT = {"wrench": (0.36, 0.6, 1.0, 1.0), "picture": (0.85, 0.45, 0.45, 1.0),
              "gear": (0.8, 0.8, 0.8, 1.0), "look": (0.75, 0.58, 0.95, 1.0),
              "mode_object": (0.87, 0.87, 0.87, 1.0), "mode_edit": (0.87, 0.87, 0.87, 1.0),
              "mode_sculpt": (0.87, 0.87, 0.87, 1.0),
              "collection_01": (0.89, 0.38, 0.36, 1.0), "collection_02": (0.95, 0.64, 0.35, 1.0),
              "collection_03": (0.93, 0.86, 0.25, 1.0), "collection_04": (0.5, 0.8, 0.5, 1.0),
              "collection_05": (0.38, 0.6, 0.9, 1.0), "collection_06": (0.6, 0.45, 0.85, 1.0),
              "collection_07": (0.9, 0.55, 0.8, 1.0), "collection_08": (0.6, 0.45, 0.35, 1.0)}
ACCENT = {"OBJECT": ((0.941, 0.549, 0.0, 1.0), (0.647, 0.376, 0.122, 1.0)),
          "SCULPT": ((0.29, 0.565, 1.0, 1.0), (0.227, 0.396, 0.69, 1.0)),
          "EDIT": ((0.122, 0.788, 0.478, 1.0), (0.176, 0.49, 0.341, 1.0))}
BUTTON_GLYPHS = ("smode:", "files:", "look:step")
NOTES = ("in:", "outline-label", "mirror-label", "axis-label")
DIMMED = ("mshow:", "oshow:", "cshow")
LEFT = ("osel:",)
DIM = (0.76, 0.76, 0.76, 1.0)
SILENT = ("label", "heading", "title")
WHITE_TEXT = (1.0, 1.0, 1.0, 1.0)
CORNER_STEPS = 4
HOVER_LIFT = 0.06
DISABLED_FADE = 0.45
OUTLINE = 0.0007
RING = 0.001
TAB_RADIUS = 0.008
CARD_RADIUS = 0.003
MAX_RADIUS = 0.0045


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
    return item.kind != "glyph" or item.key.startswith(BUTTON_GLYPHS)


def ringed(shapes, rect, radius, inner, outline, width):
    shapes.append((rounded(rect, radius), outline))
    shapes.append((rounded(shrink(rect, width), max(0.0, radius - width)), inner))


def tab(item, hover, palette, accent):
    if item.value:
        return [], WHITE_TEXT
    inner = palette["regions"]["panel"]
    if item.key == hover and item.enabled:
        inner = lighten(inner, HOVER_LIFT)
    if not item.enabled:
        inner = faded(inner, DISABLED_FADE)
    shapes = []
    if item.on:
        ringed(shapes, item.rect, TAB_RADIUS, inner, accent[0], RING)
    else:
        shapes.append((rounded(item.rect, TAB_RADIUS), inner))
    return shapes, WHITE_TEXT



def swatch(item, hover, palette):
    code = item.label
    try:
        color = tuple(int(code[i:i + 2], 16) / 255.0 for i in (1, 3, 5)) + (1.0,)
    except ValueError:
        color = DIM
    style = palette["widgets"][STYLE["button"]]
    radius = min(MAX_RADIUS, style["roundness"] * (item.rect[3] - item.rect[1]) * 0.5)
    ring = WHITE_TEXT if item.on else style["outline"]
    inner = lighten(color, HOVER_LIFT) if item.key == hover else color
    shapes = []
    ringed(shapes, item.rect, radius, inner, ring, RING * 2.0 if item.on else OUTLINE)
    return shapes, None


def widget(item, hover, palette, accent):
    if item.kind == "swatch":
        return swatch(item, hover, palette)
    if item.kind in SILENT:
        return [], DIM if item.key.startswith(NOTES) else None
    if item.kind == "bigtab":
        return tab(item, hover, palette, ACCENT[accent])
    ring, fill = ACCENT[accent]
    style = palette["widgets"][STYLE.get(item.kind, "wcol_regular")]
    height = item.rect[3] - item.rect[1]
    radius = min(MAX_RADIUS, style["roundness"] * height * 0.5)
    lit = item.on and item.kind != "slider" and embossed(item)
    if item.kind == "panelhead":
        inner = palette["regions"]["panelhead"]
    elif item.kind == "field":
        inner = palette["regions"]["card"]
    else:
        inner = fill if lit else style["inner"]
    if item.key == hover and item.enabled:
        inner = lighten(inner, HOVER_LIFT)
    shapes = []
    if embossed(item) or item.key == hover:
        if not item.enabled:
            inner = faded(inner, DISABLED_FADE)
        ringed(shapes, item.rect, radius, inner, ring if lit else style["outline"],
               RING if lit else OUTLINE)
    if item.kind == "slider" and item.enabled and item.value > 0.0:
        x0, y0, x1, y1 = shrink(item.rect, OUTLINE)
        part = (x0, y0, x0 + (x1 - x0) * min(1.0, item.value), y1)
        shapes.append((rounded(part, min(radius, (part[2] - part[0]) / 2.0)), fill))
    text = style["text_sel"] if lit or item.kind == "slider" else style["text"]
    if not item.enabled:
        text = faded(text, DISABLED_FADE * 0.6)
    elif item.key.startswith(DIMMED) and not item.on:
        text = faded(text, DISABLED_FADE)
    return shapes, text


def align(item):
    if item.kind in ("heading", "panelhead", "title", "field") or item.key == "status":
        return "left"
    if item.key.startswith(NOTES + LEFT):
        return "left"
    return "right" if item.key == "fps" else "center"
