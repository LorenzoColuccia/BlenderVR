from . import color_spec, mathx
from .panel import ROW, cell

HINT = "Pick from the model: give 'Pick color' a button in Settings"
SWATCH_COLUMNS = 6


def card(rows, state):
    paint = state.get("paint")
    if not paint:
        return
    rgb = paint["color"]
    hsv = color_spec.resolve(rgb, state.get("color_hsv"))
    rows.card("Color")
    rows.row([cell("color-now", color_spec.to_hex(rgb), "swatch"),
              cell("color-hex", "Color " + color_spec.to_hex(rgb), "label", weight=3.0)])
    rows.row([cell(key, color_spec.label(index, hsv), "slider", value=hsv[index])
              for index, key in enumerate(color_spec.CHANNEL_KEYS)])
    rows.grid([cell(f"color:{index}", code, "swatch",
                    on=color_spec.close(rgb, color_spec.from_hex(code)))
               for index, code in enumerate(color_spec.PALETTE)], ROW, SWATCH_COLUMNS)
    rows.row([cell("colorfill", "Fill all"),
              cell("colorshow", "Show colors", "toggle", on=bool(paint.get("show")))])
    rows.row([cell("color-hint", state.get("color_note") or HINT, "label")])


def remember(tools, rgb):
    tools.color_hsv = color_spec.resolve(rgb, tools.color_hsv)


def on_swatch(menu, name, item):
    if not name.isdigit() or int(name) >= len(color_spec.PALETTE):
        return
    rgb = color_spec.from_hex(color_spec.PALETTE[int(name)])
    menu.scene.set_paint_color(rgb)
    menu.tools.color_hsv = color_spec.to_hsv(rgb)
    menu.tools.color_note = None


def on_fill(menu, name, item):
    _, text, steps = menu.scene.paint_fill()
    menu.tools.color_note = text
    menu.log.push("paint", steps)


def on_show(menu, name, item):
    paint = (menu.last_state or {}).get("paint") or {}
    menu.scene.look_set("color", "MATERIAL" if paint.get("show") else "VERTEX")


def slide(menu, key, unit):
    if key not in color_spec.CHANNEL_KEYS:
        return False
    paint = (menu.last_state or {}).get("paint")
    if paint:
        hsv = color_spec.resolve(paint["color"], menu.tools.color_hsv)
        hsv = color_spec.with_channel(hsv, color_spec.CHANNEL_KEYS.index(key), unit)
        menu.tools.color_hsv = hsv
        menu.scene.set_paint_color(color_spec.to_rgb(hsv))
    return True


def pick(session):
    frame = session.last_frame
    hand = None if frame is None else frame.hand("right")
    if hand is None or not hand.active:
        return
    rgb, text = session.scene.paint_pick(hand.aim[0], mathx.pose_forward(hand.aim))
    if rgb is not None:
        remember(session.tool_state, rgb)
    session.tool_state.color_note = text
    session.tool_state.note = text


HANDLERS = {"color": on_swatch, "colorfill": on_fill, "colorshow": on_show}
