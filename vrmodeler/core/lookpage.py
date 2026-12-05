from . import lens, look
from .panel import cell, glyph


def toggles(prefix, options, current, enabled=True):
    return [cell(f"look:{prefix}:{key}", label, "toggle", on=key == current, enabled=enabled)
            for key, label in options]


def lens_card(rows_, state):
    chosen = lens.clean(state.get("lens"))
    rows_.card("Lens")
    rows_.row([cell(f"lens:{key}", label, "toggle", on=key == chosen) for key, label in lens.SIZES])


def rows(rows_, state):
    data = state.get("look")
    if not data:
        rows_.card("Look")
        rows_.row([cell("hint", "Look is not available here", "label")])
        lens_card(rows_, state)
        return
    ok = look.enabled(data)
    rows_.card("View")
    rows_.row(toggles("type", look.TYPES, data["type"]))
    rows_.card("Light")
    rows_.row(toggles("light", look.LIGHTS, data["light"], ok["light"]))
    rows_.row([glyph("look:step:-1", "left", enabled=ok["name"], weight=0.6),
               cell("look-name", look.name_text(data), "label", weight=3.0),
               glyph("look:step:1", "right", enabled=ok["name"], weight=0.6),
               cell("look:world", "World light", "toggle", on=bool(data["world"]),
                    enabled=ok["world"], weight=1.8)])
    rows_.card("Color")
    rows_.row(toggles("color", look.COLORS, data["color"], ok["color"]))
    rows_.card("Effects")
    rows_.row([cell(f"look:fx:{key}", label, "toggle", on=bool(data[key]), enabled=ok[key])
               for key, label in look.EFFECTS])
    rows_.row([cell("look:reset", "Reset look")])
    lens_card(rows_, state)
