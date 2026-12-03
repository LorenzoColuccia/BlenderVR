from . import modifiers
from .panel import ROW, cell, glyph

MAX_SHOWN = 8
NAME_WEIGHT = 5.0


def adding(rows):
    rows.card("Add Modifier")
    rows.grid([cell("madd:" + kind, modifiers.label(kind)) for kind in modifiers.ORDER], ROW, 3)
    rows.row([cell("mcancel", "Cancel")])


def params(rows, index, entry):
    specs = modifiers.params(entry["type"])
    values = entry.get("values", {})
    axes = [p for p in specs if p.kind == "axis"]
    if axes:
        rows.row([cell("axis-label", "Axis", "label")] +
                 [cell(f"mset:{index}:{p.prop}", p.label, "toggle", on=bool(values.get(p.prop)))
                  for p in axes])
    for param in specs:
        if param.kind == "axis" or param.prop not in values:
            continue
        value = values[param.prop]
        rows.row([cell(f"mset:{index}:{param.prop}", modifiers.text(param, value), "slider",
                       value=modifiers.to_unit(param, value))])


def stack(rows, state):
    entries = state.get("modifiers") or []
    opened = state.get("open_mod")
    mode = state.get("mode")
    rows.card("Modifiers")
    for index, entry in enumerate(entries[:MAX_SHOWN]):
        last = index == len(entries) - 1
        shown = entry.get("show", True)
        rows.row([glyph(f"mshow:{index}", "eye" if shown else "eye_off", on=shown),
                  cell(f"mopen:{index}", entry["name"], "panelhead", on=entry["name"] == opened,
                       weight=NAME_WEIGHT),
                  glyph(f"mup:{index}", "up", enabled=index > 0),
                  glyph(f"mdown:{index}", "down", enabled=not last),
                  glyph(f"mapply:{index}", "apply", enabled=mode != "EDIT"),
                  glyph(f"mdel:{index}", "remove")])
        if entry["name"] == opened:
            params(rows, index, entry)
    if len(entries) > MAX_SHOWN:
        rows.row([cell("more", f"+{len(entries) - MAX_SHOWN} more", "label")])
    if not entries:
        rows.row([cell("empty", "No modifiers", "label")])
    rows.end()
    rows.row([cell("madd", "Add Modifier", icon=("glyph", "plus"))])


def rows(rows_, state):
    if not state.get("can_edit"):
        rows_.card("Modifiers")
        rows_.row([cell("heading", "Select a mesh object", "label")])
    elif state.get("adding"):
        adding(rows_)
    else:
        stack(rows_, state)
