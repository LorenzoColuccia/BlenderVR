from ..core import glyphs
from . import icons, theme, thumbs, widgets
from .gpu_draw import (TEXT_PAD, colored, colored_batch, draw_batch, fit, flat, image, pose_matrix,
                       square, text, text_width)

TEXT_HEIGHT = 0.45
TILE_LABEL = 0.24
ICON_FILL = 0.86
GLYPH_FILL = 0.8
BADGE_HEIGHT = 0.012
TOOLTIP = 0.018
BADGE_COLOR = (0.07, 0.07, 0.09, 0.7)
WHITE = (1.0, 1.0, 1.0, 0.95)
BACK_SHADE = 0.55


def tile_parts(rect):
    x0, y0, x1, y1 = rect
    label = (y1 - y0) * TILE_LABEL
    return square((x0, y0 + label, x1, y1), ICON_FILL), (x0, y0, x1, y0 + label)


def leading(rect):
    height = rect[3] - rect[1]
    return square((rect[0], rect[1], rect[0] + height, rect[3]), GLYPH_FILL)


def icon_rect(item):
    if item.kind == "tile":
        return tile_parts(item.rect)[0]
    if item.kind in ("tool", "glyph", "ptab"):
        return square(item.rect, GLYPH_FILL if item.kind == "glyph" else ICON_FILL)
    return leading(item.rect)


TOOL_BATCHES = {}
CACHE = {"key": None}


def tool_batch(name, rect):
    key = (name, rect)
    if key not in TOOL_BATCHES:
        shape = icons.tool_triangles(name)
        if shape is None:
            return None
        points, colors = shape
        TOOL_BATCHES[key] = colored_batch([((p,), c) for p, c in zip(fit(rect, points), colors)])
    return TOOL_BATCHES[key]


def draw_icons(matrix, found):
    placeholders = []
    for kind, name, rect, color in found:
        if kind == "tool":
            draw_batch(matrix, tool_batch(name, rect))
            continue
        texture = icons.texture(name) if kind == "brush" else thumbs.texture(name)
        if texture is not None:
            image(matrix, rect, texture)
        elif kind == "thumb":
            placeholders.append((fit(square(rect, 0.6), glyphs.triangles("picture")), color))
    colored(matrix, placeholders)


def label_rect(item):
    if item.kind == "tile":
        return tile_parts(item.rect)[1]
    if item.icon is not None or item.kind == "panelhead":
        height = item.rect[3] - item.rect[1]
        return (item.rect[0] + height * 0.9, item.rect[1], item.rect[2], item.rect[3])
    return item.rect


def prepare(data, palette):
    key = (data["items"], data["hover"], data.get("regions"))
    if CACHE["key"] == key:
        return CACHE
    shapes = [(flat(rect), palette["regions"][name]) for name, rect in data.get("regions", ())]
    glyph_shapes, found, texts = [], [], []
    for item in data["items"]:
        parts, color = widgets.widget(item, data["hover"], palette)
        shapes += parts
        color = color or palette["widgets"]["wcol_regular"]["text"]
        if item.kind == "panelhead":
            arrow = "down" if item.on else "right"
            glyph_shapes.append((fit(leading(item.rect), glyphs.triangles(arrow)), color))
        if item.icon is not None:
            kind, name = item.icon[0], item.icon[1]
            if kind == "glyph":
                tint = widgets.GLYPH_TINT.get(name, color)
                glyph_shapes.append((fit(icon_rect(item), glyphs.triangles(name)), tint))
            else:
                found.append((kind, name, icon_rect(item), color))
        if item.kind not in ("tool", "glyph", "ptab") and item.label:
            rect = label_rect(item)
            height = (rect[3] - rect[1]) * (0.8 if item.kind == "tile" else TEXT_HEIGHT)
            texts.append((item.label, rect, color, height, widgets.align(item)))
    tip = next((i for i in data["items"] if i.key == data["hover"]
                and i.kind in ("tool", "ptab")), None)
    CACHE.update(key=key, fill=colored_batch(shapes), glyphs=colored_batch(glyph_shapes),
                 icons=found, texts=texts, tip=tip)
    return CACHE


def draw_back(matrix, data, palette):
    base = palette["regions"]["panel"]
    shade = tuple(c * BACK_SHADE for c in base[:3]) + (1.0,)
    colored(matrix, [(flat(rect), shade) for name, rect in data.get("regions", ())
                     if name == "panel"])


def draw_panel(data):
    icons.new_frame()
    thumbs.new_frame()
    palette = theme.colors()
    matrix = pose_matrix(data["pose"])
    if data.get("back"):
        draw_back(matrix, data, palette)
        return
    ready = prepare(data, palette)
    draw_batch(matrix, ready["fill"])
    draw_batch(matrix, ready["glyphs"])
    draw_icons(matrix, ready["icons"])
    for label, rect, color, height, align in ready["texts"]:
        text(matrix, label, rect, color, height, align)
    if ready["tip"] is not None:
        tooltip(matrix, ready["tip"], palette)


def tooltip(matrix, item, palette):
    height = TOOLTIP * TEXT_HEIGHT * 1.2
    width = text_width(item.label, height) + 2.0 * TEXT_PAD
    cy = (item.rect[1] + item.rect[3]) / 2.0
    if item.rect[0] > 0.0:
        rect = (item.rect[0] - 0.004 - width, cy - TOOLTIP / 2.0, item.rect[0] - 0.004,
                cy + TOOLTIP / 2.0)
    else:
        rect = (item.rect[2] + 0.004, cy - TOOLTIP / 2.0, item.rect[2] + 0.004 + width,
                cy + TOOLTIP / 2.0)
    colored(matrix, [(widgets.rounded(rect, 0.003), palette["regions"]["tooltip"])])
    text(matrix, item.label, rect, WHITE, height)


def draw_badge(data):
    matrix = pose_matrix(data["pose"])
    width = text_width(data["text"], BADGE_HEIGHT)
    rect = (-width / 2.0 - 0.004, -BADGE_HEIGHT, width / 2.0 + 0.004, BADGE_HEIGHT * 0.6)
    colored(matrix, [(widgets.rounded(rect, 0.004), BADGE_COLOR)])
    text(matrix, data["text"], rect, WHITE, BADGE_HEIGHT)
