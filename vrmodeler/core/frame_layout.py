from . import pages, tabs
from .panel import (
    BODY,
    CARD_GAP,
    FOOTER,
    MIN_HEIGHT,
    PAD,
    ROW,
    Layout,
    Rows,
    cell,
    glyph,
)

FOOT_MARGIN = 0.004


def page_switch(rows, state):
    names = state.get("tabs") or ()
    if len(names) > 1 and state.get("page") in names:
        rows.row([cell("ptab:" + name, name, "toggle", on=name == state.get("page"))
                  for name in names], ROW)


def footer(state, height):
    rows = Rows(-BODY / 2.0 + PAD, BODY / 2.0 - PAD, -height + FOOT_MARGIN + FOOTER)
    rows.row([cell("status", state.get("status") or "", "label", weight=5.0),
              cell("fps", f"{state.get('fps', 0.0):.0f} fps", "label", weight=1.0),
              glyph("close", "remove", weight=0.6)], FOOTER)
    return rows.items


def layout(state):
    rows = Rows(-BODY / 2.0 + PAD, BODY / 2.0 - PAD, -PAD)
    page_switch(rows, state)
    pages.page(rows, state)
    base = max(MIN_HEIGHT, CARD_GAP + FOOTER + FOOT_MARGIN - rows.bottom())
    rail = tabs.plan(state, base)
    height = max(base, tabs.need(len(rail.entries)))
    items = (tuple(rows.items) + tuple(footer(state, height))
             + tuple(tabs.items(state, height, rail)))
    body = ("panel", (-BODY / 2.0, -height, BODY / 2.0, 0.0))
    return Layout(items, (body,) + tuple(rows.regions), height, tabs.border(state, height, rail),
                  state.get("mode") or "OBJECT", rail.shown)
