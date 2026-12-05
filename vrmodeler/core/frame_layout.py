from . import pages
from .panel import FOOTER, GAP, HEADER, PAD, TOOL, WIDTH, Item, Layout, Rows, cell
from .toolstate import UTILITIES

MODES = (("OBJECT", "Object"), ("SCULPT", "Sculpt"), ("EDIT", "Edit"))
BUTTON = 0.024


def header(state, y):
    mode = state.get("mode") or "OBJECT"
    can_edit = bool(state.get("can_edit"))
    right = WIDTH / 2.0 - PAD
    top = y - (HEADER - BUTTON) / 2.0
    close = Item("close", "remove", (right - BUTTON, top - BUTTON, right, top), "glyph",
                 icon=("glyph", "remove"))
    dock_right = close.rect[0] - 2.0 * GAP
    dock_left = dock_right - len(UTILITIES) * BUTTON - (len(UTILITIES) - 1) * GAP
    utilities = []
    for index, name in enumerate(UTILITIES):
        x = dock_left + index * (BUTTON + GAP)
        utilities.append(Item("ptab:" + name, name, (x, top - BUTTON, x + BUTTON, top), "ptab",
                              on=name == state.get("page"), icon=pages.tab_icon(name, state)))
    rows = Rows(-WIDTH / 2.0 + PAD, dock_left - 3.0 * GAP, top)
    rows.row([cell("mode:" + key, label, "mode", on=key == mode,
                   enabled=key == "OBJECT" or can_edit) for key, label in MODES], BUTTON)
    dock = ("dock", (dock_left - GAP, y - HEADER, dock_right + GAP, y))
    return rows.items + utilities + [close], y - HEADER, dock


def toolbar(tools, state, top):
    x0 = -WIDTH / 2.0 + GAP
    y = top - PAD
    items = []
    current = state.get("tool")
    for key, label, icon in tools:
        rect = (x0, y - TOOL, x0 + TOOL, y)
        items.append(Item("tool:" + key, label, rect, "tool", on=key == current, icon=icon))
        y -= TOOL + GAP
    return items, y


def tab_strip(state, top):
    x1 = WIDTH / 2.0 - GAP
    y = top - PAD
    items = []
    for name in state.get("tabs") or ():
        rect = (x1 - TOOL, y - TOOL, x1, y)
        items.append(Item("ptab:" + name, name, rect, "ptab", on=name == state.get("page"),
                          icon=pages.tab_icon(name, state)))
        y -= TOOL + GAP
    return items, y


def footer(state, y):
    rows = Rows(-WIDTH / 2.0 + PAD, WIDTH / 2.0 - PAD, y)
    text = state.get("status") or ""
    rows.row([cell("status", text, "label", weight=4.0),
              cell("fps", f"{state.get('fps', 0.0):.0f} fps", "label")], FOOTER)
    return rows.items, y - FOOTER


def utility_area(state, top):
    body = Rows(-WIDTH / 2.0 + PAD, WIDTH / 2.0 - PAD, top - PAD)
    pages.page(body, state)
    bottom = body.bottom() - PAD
    return body.items, [("body", (-WIDTH / 2.0, bottom, WIDTH / 2.0, top))], bottom


def work_area(state, top):
    items, regions = [], []
    settings = Rows(-WIDTH / 2.0 + PAD, WIDTH / 2.0 - PAD, top - GAP)
    pages.tool_settings(settings, state)
    y = top
    if settings.items:
        items += settings.items
        y = settings.bottom() - GAP
        regions.append(("toolheader", (-WIDTH / 2.0, y, WIDTH / 2.0, top)))
    tools = pages.toolbar(state)
    left = -WIDTH / 2.0
    tool_bottom = y
    if tools:
        bar, tool_bottom = toolbar(tools, state, y)
        items += bar
        left += TOOL + 2.0 * GAP
    right = WIDTH / 2.0
    strip_bottom = y
    if len(state.get("tabs") or ()) > 1:
        strip, strip_bottom = tab_strip(state, y)
        items += strip
        right -= TOOL + 2.0 * GAP
    body = Rows(left + PAD, right - PAD, y - PAD)
    pages.page(body, state)
    items += body.items
    bottom = min(body.bottom(), tool_bottom, strip_bottom) - PAD
    if tools:
        regions.append(("toolbar", (-WIDTH / 2.0, bottom, left, y)))
    regions.append(("body", (left, bottom, right, y)))
    if right < WIDTH / 2.0:
        regions.append(("tabs", (right, bottom, WIDTH / 2.0, y)))
    return items, regions, bottom


def layout(state):
    head, y, dock = header(state, 0.0)
    items = list(head)
    regions = [("header", (-WIDTH / 2.0, y, WIDTH / 2.0, 0.0)), dock]
    area = utility_area if state.get("page") in UTILITIES else work_area
    more, parts, bottom = area(state, y)
    items += more
    regions += parts
    foot, end = footer(state, bottom)
    items += foot
    regions.append(("footer", (-WIDTH / 2.0, end, WIDTH / 2.0, bottom)))
    regions.insert(0, ("panel", (-WIDTH / 2.0, end, WIDTH / 2.0, 0.0)))
    return Layout(tuple(items), tuple(regions), -end)
