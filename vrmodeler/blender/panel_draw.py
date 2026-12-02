from ..core import glyphs
from . import icons, theme, thumbs, widgets
from .gpu_draw import (TEXT_PAD, colored, draw_tool, fit, flat, image, pose_matrix, square, text,
                       text_width)

TEXT_HEIGHT = 0.45
TILE_LABEL = 0.24
ICON_FILL = 0.86
GLYPH_FILL = 0.8
BADGE_HEIGHT = 0.012
TOOLTIP = 0.018
BADGE_COLOR = (0.07, 0.07, 0.09, 0.7)
WHITE = (1.0, 1.0, 1.0, 0.95)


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
    if item.kind in ("tool", "glyph"):
        return square(item.rect, ICON_FILL if item.kind == "tool" else GLYPH_FILL)
    return leading(item.rect)


def draw_icon(matrix, item, color, glyph_shapes):
    kind, name = item.icon
    rect = icon_rect(item)
    if kind in ("brush", "thumb"):
        texture = icons.texture(name) if kind == "brush" else thumbs.texture(name)
        if texture is not None:
            image(matrix, rect, texture)
        elif kind == "thumb":
            glyph_shapes.append((fit(square(rect, 0.6), glyphs.triangles("picture")), color))
    elif kind == "tool":
        shape = icons.tool_triangles(name)
        if shape is not None:
            draw_tool(matrix, rect, shape)
    elif kind == "glyph":
        glyph_shapes.append((fit(rect, glyphs.triangles(name)), color))


def label_rect(item):
    if item.kind == "tile":
        return tile_parts(item.rect)[1]
    if item.icon is not None or item.kind == "panelhead":
        height = item.rect[3] - item.rect[1]
        return (item.rect[0] + height * 0.9, item.rect[1], item.rect[2], item.rect[3])
    return item.rect


def draw_panel(data):
    icons.new_frame()
    thumbs.new_frame()
    palette = theme.colors()
    matrix = pose_matrix(data["pose"])
    shapes = [(flat(rect), palette["regions"][name]) for name, rect in data.get("regions", ())]
    texts = []
    for item in data["items"]:
        parts, color = widgets.widget(item, data["hover"], palette)
        shapes += parts
        texts.append((item, color or palette["widgets"]["wcol_regular"]["text"]))
    colored(matrix, shapes)
    glyph_shapes = []
    for item, color in texts:
        if item.kind == "panelhead":
            glyph_shapes.append((fit(leading(item.rect), glyphs.triangles(
                "down" if item.on else "right")), color))
        if item.icon is not None:
            draw_icon(matrix, item, color, glyph_shapes)
    colored(matrix, glyph_shapes)
    for item, color in texts:
        if item.kind in ("tool", "glyph") or not item.label:
            continue
        rect = label_rect(item)
        height = (rect[3] - rect[1]) * (0.8 if item.kind == "tile" else TEXT_HEIGHT)
        text(matrix, item.label, rect, color, height, widgets.align(item))
    tool = next((i for i in data["items"] if i.key == data["hover"] and i.kind == "tool"), None)
    if tool is not None:
        tooltip(matrix, tool, palette)


def tooltip(matrix, item, palette):
    height = TOOLTIP * TEXT_HEIGHT * 1.2
    width = text_width(item.label, height) + 2.0 * TEXT_PAD
    cy = (item.rect[1] + item.rect[3]) / 2.0
    rect = (item.rect[2] + 0.004, cy - TOOLTIP / 2.0, item.rect[2] + 0.004 + width, cy + TOOLTIP / 2.0)
    colored(matrix, [(widgets.rounded(rect, 0.003), palette["regions"]["tooltip"])])
    text(matrix, item.label, rect, WHITE, height)


def draw_badge(data):
    matrix = pose_matrix(data["pose"])
    width = text_width(data["text"], BADGE_HEIGHT)
    rect = (-width / 2.0 - 0.004, -BADGE_HEIGHT, width / 2.0 + 0.004, BADGE_HEIGHT * 0.6)
    colored(matrix, [(widgets.rounded(rect, 0.004), BADGE_COLOR)])
    text(matrix, data["text"], rect, WHITE, BADGE_HEIGHT)
