from . import pages
from .panel import FOOTER, GAP, HEADER, PAD, TOOL, WIDTH, Item, Layout, Rows, cell, glyph
from .toolstate import GLOBAL_TABS

MODES = (("OBJECT", "Object"), ("SCULPT", "Sculpt"), ("EDIT", "Edit"))
SELECT_MODES = ("vert", "edge", "face")


def header(state, y):
    mode = state.get("mode") or "OBJECT"
    can_edit = bool(state.get("can_edit"))
    rows = Rows(-WIDTH / 2.0 + PAD, WIDTH / 2.0 - PAD, y - (HEADER - 0.022) / 2.0)
    cells = [cell("mode:" + key, label, "mode", on=key == mode,
                  enabled=key == "OBJECT" or can_edit, weight=1.6) for key, label in MODES]
    cells.append(cell("spacer", "", "label", weight=0.4))
    if mode == "EDIT":
        chosen = state.get("select_mode") or (True, False, False)
        cells += [glyph(f"smode:{i}", name, on=bool(chosen[i]), weight=0.6)
                  for i, name in enumerate(SELECT_MODES)]
    else:
        cells.append(cell("spacer2", "", "label", weight=1.8))
    cells.append(glyph("close", "remove", weight=0.6))
    rows.row(cells, 0.022)
    return rows.items, y - HEADER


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
        if name == GLOBAL_TABS[0] and items:
            y -= TOOL * 0.4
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


def layout(state):
    items, regions = [], []
    head, y = header(state, 0.0)
    items += head
    regions.append(("header", (-WIDTH / 2.0, y, WIDTH / 2.0, 0.0)))
    settings = Rows(-WIDTH / 2.0 + PAD, WIDTH / 2.0 - PAD, y - GAP)
    pages.tool_settings(settings, state)
    if settings.items:
        items += settings.items
        bottom = settings.bottom() - GAP
        regions.append(("toolheader", (-WIDTH / 2.0, bottom, WIDTH / 2.0, y)))
        y = bottom
    tools = pages.toolbar(state)
    left = -WIDTH / 2.0
    tool_bottom = y
    if tools:
        bar, tool_bottom = toolbar(tools, state, y)
        items += bar
        left += TOOL + 2.0 * GAP
    strip, strip_bottom = tab_strip(state, y)
    items += strip
    right = WIDTH / 2.0 - TOOL - 2.0 * GAP
    body = Rows(left + PAD, right - PAD, y - PAD)
    pages.page(body, state)
    items += body.items
    bottom = min(body.bottom(), tool_bottom, strip_bottom) - PAD
    if tools:
        regions.append(("toolbar", (-WIDTH / 2.0, bottom, left, y)))
    regions.append(("body", (left, bottom, right, y)))
    regions.append(("tabs", (right, bottom, WIDTH / 2.0, y)))
    foot, end = footer(state, bottom)
    items += foot
    regions.append(("footer", (-WIDTH / 2.0, end, WIDTH / 2.0, bottom)))
    regions.insert(0, ("panel", (-WIDTH / 2.0, end, WIDTH / 2.0, 0.0)))
    return Layout(tuple(items), tuple(regions), -end)
