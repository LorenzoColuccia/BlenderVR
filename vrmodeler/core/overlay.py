from . import mathx
from .inputs import HANDS

RAY_LENGTH = 4.0
AXIS = 0.04
COLORS = {
    "idle": (0.45, 0.65, 1.0, 0.85),
    "hover": (1.0, 0.85, 0.2, 1.0),
    "held": (0.3, 1.0, 0.45, 1.0),
}
SIM_HELP = (
    "Mouse: point  |  Wheel: push/pull hand  |  Ctrl+Wheel: zoom view",
    "Left click hold: grab  |  T: trigger  |  A / B: buttons",
    "Tab: switch hand  |  Esc: stop simulator",
)


def hand_state(view, side):
    if side in view["held"]:
        return "held"
    if side in view["hover"]:
        return "hover"
    return "idle"


def segments(view):
    frame = view["frame"]
    out = []
    for side in HANDS:
        hand = frame.hand(side)
        if not hand.active:
            continue
        start = hand.aim[0]
        end = mathx.add(start, mathx.mul(mathx.pose_forward(hand.aim), RAY_LENGTH))
        coords = [start, end]
        for axis in ((AXIS, 0.0, 0.0), (0.0, AXIS, 0.0), (0.0, 0.0, AXIS)):
            tip = mathx.add(hand.grip[0], mathx.q_rotate(hand.grip[1], axis))
            coords += [hand.grip[0], tip]
        out.append((COLORS[hand_state(view, side)], coords))
    return out


def hud_lines(view):
    stats = view["stats"]
    lines = [
        f"VR Modeler  |  {view['kind']}  |  {view['status']}",
        "{:.0f} fps  |  frame p95 {:.1f} ms  |  work avg {:.2f} ms, max {:.2f} ms".format(
            stats["fps"], stats["interval_ms_p95"], stats["work_ms_avg"], stats["work_ms_max"]),
    ]
    for side in HANDS:
        state = hand_state(view, side)
        if state != "idle":
            name = view[state][side]
            lines.append(f"{side}: {state} {name}")
    if view["errors"]:
        lines.append(f"errors: {view['errors']}  last: {view['last_error'][:80]}")
    if view["kind"] == "sim":
        lines.extend(SIM_HELP)
    if view.get("progress") is not None:
        lines.append(f"replay {view['progress'] * 100.0:.0f}%")
    return lines
