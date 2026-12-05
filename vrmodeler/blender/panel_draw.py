from ..core import glyphs
from . import icons, panel_shapes, panel_text, prim_icons, theme, thumbs, widgets
from .gpu_draw import (
    TEXT_PAD,
    colored,
    colored_batch,
    draw_batch,
    fit,
    image,
    pose_matrix,
    square,
    text,
    text_width,
)

TOOLTIP = 0.018
BADGE_HEIGHT = 0.012
BADGE_COLOR = (0.07, 0.07, 0.09, 0.7)
HINT_HEIGHT = 0.011
HINT_ROW = 0.016
HINT_PAD = 0.006
HINT_KEY = (0.7, 0.72, 0.78, 0.95)
WHITE = (1.0, 1.0, 1.0, 0.95)
TOOLTIP_KINDS = ("bigtab",)
TOOL_BATCHES = {}
VECTOR_ICONS = {"tool": icons.tool_triangles, "prim": prim_icons.triangles}
CACHE = {"key": None}


def tool_batch(kind, name, rect):
    key = (kind, name, rect)
    if key not in TOOL_BATCHES:
        shape = VECTOR_ICONS[kind](name)
        if shape is None:
            return None
        points, colors = shape
        TOOL_BATCHES[key] = colored_batch([((p,), c) for p, c in zip(fit(rect, points), colors)])
    return TOOL_BATCHES[key]


def draw_icons(matrix, found):
    placeholders = []
    for kind, name, rect, color in found:
        if kind in VECTOR_ICONS:
            draw_batch(matrix, tool_batch(kind, name, rect))
            continue
        texture = icons.texture(name) if kind == "brush" else thumbs.texture(name)
        if texture is not None:
            image(matrix, rect, texture)
        elif kind == "thumb":
            placeholders.append((fit(square(rect, 0.6), glyphs.triangles("picture")), color))
    colored(matrix, placeholders)


def prepare(data, palette):
    accent = data.get("accent") or "OBJECT"
    key = (data["items"], data["hover"], data.get("regions"), data.get("border"), accent)
    if CACHE["key"] == key:
        return CACHE
    shapes = panel_shapes.body(data, palette, accent)
    glyph_shapes, found, texts = [], [], []
    for item in data["items"]:
        parts, color = widgets.widget(item, data["hover"], palette, accent)
        shapes += parts
        color = color or palette["widgets"]["wcol_regular"]["text"]
        if item.kind == "panelhead":
            arrow = "down" if item.on else "right"
            glyph_shapes.append((fit(panel_text.leading(item.rect), glyphs.triangles(arrow)), color))
        if item.icon is not None:
            kind, name = item.icon[0], item.icon[1]
            rect = panel_text.icon_rect(item)
            if kind == "glyph":
                tint = widgets.GLYPH_TINT.get(name, color)
                if not item.enabled:
                    tint = widgets.faded(tint, widgets.DISABLED_FADE)
                glyph_shapes.append((fit(rect, glyphs.triangles(name)), tint))
            else:
                found.append((kind, name, rect, color))
        if item.kind not in ("glyph", "bigtab", "swatch") and item.label:
            texts += panel_text.texts(item, color, widgets.align(item))
    tip = next((i for i in data["items"] if i.key == data["hover"]
                and i.kind in TOOLTIP_KINDS), None)
    CACHE.update(key=key, fill=colored_batch(shapes), glyphs=colored_batch(glyph_shapes),
                 icons=found, texts=texts, tip=tip)
    return CACHE


def draw_back(matrix, data, palette):
    colored(matrix, panel_shapes.back(data, palette))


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
    height = TOOLTIP * panel_text.TEXT_HEIGHT * 1.2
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


def draw_hints(data):
    matrix = pose_matrix(data["pose"])
    rows = data["lines"]
    keys = max(text_width(key, HINT_HEIGHT) for key, _ in rows) + 2.0 * TEXT_PAD
    values = max(text_width(value, HINT_HEIGHT) for _, value in rows) + 2.0 * TEXT_PAD
    width, height = keys + values + 3.0 * HINT_PAD, HINT_ROW * len(rows) + 2.0 * HINT_PAD
    colored(matrix, [(widgets.rounded((-width / 2.0, 0.0, width / 2.0, height), 0.005), BADGE_COLOR)])
    for index, (key, value) in enumerate(rows):
        top = height - HINT_PAD - index * HINT_ROW
        left = -width / 2.0 + HINT_PAD
        text(matrix, key, (left, top - HINT_ROW, left + keys, top), HINT_KEY, HINT_HEIGHT, "left")
        text(matrix, value, (left + keys + HINT_PAD, top - HINT_ROW, width / 2.0 - HINT_PAD, top), WHITE,
             HINT_HEIGHT, "left")
