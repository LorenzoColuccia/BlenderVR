from ..core import labels
from ..core.panel import TILE_LINE
from .gpu_draw import TEXT_FIT, square, text_width

TEXT_HEIGHT = 0.45
TITLE_HEIGHT = 0.0085
TILE_TEXT = 0.0082
TILE_PAD = 0.003
ICON_FILL = 0.86
GLYPH_FILL = 0.8
TAB_FILL = 0.71


def tile_parts(item):
    x0, y0, x1, y1 = item.rect
    label = TILE_LINE * item.lines + TILE_PAD
    return square((x0, y0 + label, x1, y1), ICON_FILL), (x0, y0, x1, y0 + label)


def leading(rect):
    height = rect[3] - rect[1]
    return square((rect[0], rect[1], rect[0] + height, rect[3]), GLYPH_FILL)


def icon_rect(item):
    if item.kind == "tile":
        return tile_parts(item)[0]
    if item.kind == "bigtab":
        return square(item.rect, TAB_FILL)
    if item.kind == "glyph":
        return square(item.rect, GLYPH_FILL)
    return leading(item.rect)


def label_rect(item):
    if item.kind == "tile":
        return tile_parts(item)[1]
    if item.icon is not None or item.kind == "panelhead":
        height = item.rect[3] - item.rect[1]
        return (item.rect[0] + height * 0.9, item.rect[1], item.rect[2], item.rect[3])
    return item.rect


def tile_lines(item, color):
    x0, y0, x1, y1 = label_rect(item)
    room = (x1 - x0) * TEXT_FIT
    parts = labels.split(item.label, lambda part: text_width(part, TILE_TEXT), room, item.lines)
    step = (y1 - y0) / len(parts)
    return [(part, (x0, y1 - (index + 1) * step, x1, y1 - index * step), color, TILE_TEXT, "center")
            for index, part in enumerate(parts)]


def texts(item, color, align):
    if item.kind == "tile":
        return tile_lines(item, color)
    rect = label_rect(item)
    height = TITLE_HEIGHT if item.kind == "title" else (rect[3] - rect[1]) * TEXT_HEIGHT
    return [(item.label, rect, color, height, align)]
