from . import mathx
from .inputs import HANDS

RAY_LENGTH = 4.0
AXIS = 0.04
COLORS = {
    "idle": (0.45, 0.65, 1.0, 0.85),
    "hover": (1.0, 0.85, 0.2, 1.0),
    "held": (0.3, 1.0, 0.45, 1.0),
    "world": (0.85, 0.5, 1.0, 1.0),
    "selected": (1.0, 0.55, 0.15, 0.9),
}
BOX_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
             (0, 4), (1, 5), (2, 6), (3, 7))
SIM_HELP = (
    "Mouse: point  |  Wheel: push/pull hand  |  Ctrl+Wheel: zoom view",
    "Left click: trigger (select, drag)  |  Right click: grip (near grab)",
    "Ctrl+Z: undo  |  Tab: switch hand  |  Esc: stop simulator",
)


def hand_state(view, side):
    if side in view["held"]:
        return "held"
    if side in view.get("world_hands", ()):
        return "world"
    if side in view["ray"] or side in view["near"]:
        return "hover"
    return "idle"


def hand_lines(hand, scale=1.0):
    start = hand.aim[0]
    end = mathx.add(start, mathx.mul(mathx.pose_forward(hand.aim), RAY_LENGTH * scale))
    coords = [start, end]
    size = AXIS * scale
    for axis in ((size, 0.0, 0.0), (0.0, size, 0.0), (0.0, 0.0, size)):
        tip = mathx.add(hand.grip[0], mathx.q_rotate(hand.grip[1], axis))
        coords += [hand.grip[0], tip]
    return coords


def box_lines(corners):
    coords = []
    for a, b in BOX_EDGES:
        coords += [corners[a], corners[b]]
    return coords


def segments(view):
    frame = view["frame"]
    out = []
    for side in HANDS:
        hand = frame.hand(side)
        if hand.active:
            out.append((COLORS[hand_state(view, side)], hand_lines(hand, frame.scale())))
    for state, corners in view.get("boxes", ()):
        if corners:
            out.append((COLORS[state], box_lines(corners)))
    return out


def hud_lines(view):
    stats = view["stats"]
    lines = [
        f"VR Modeler  |  {view['kind']}  |  {view['status']}",
        "{:.0f} fps  |  frame p95 {:.1f} ms  |  work avg {:.2f} ms, max {:.2f} ms".format(
            stats["fps"], stats["interval_ms_p95"], stats["work_ms_avg"], stats["work_ms_max"]),
    ]
    if view.get("nav_scale") is not None:
        hands = ", ".join(view.get("world_hands", ())) or "none"
        lines.append(f"navigation scale {view['nav_scale']:.3f}  |  world held by: {hands}"
                     f"  |  grab gain {view.get('grab_gain', 1.0):.1f}")
    for side in HANDS:
        if side in view["held"]:
            names = view["held"][side]
            lines.append(f"{side}: holding {', '.join(names[:3])}"
                         + (f" +{len(names) - 3}" if len(names) > 3 else ""))
        elif side in view["ray"] or side in view["near"]:
            lines.append(f"{side}: pointing {view['near'].get(side) or view['ray'].get(side)}")
    for side, ratio in view.get("scaling", {}).items():
        lines.append(f"{side}: scaling x{ratio:.2f}")
    if view["errors"]:
        lines.append(f"errors: {view['errors']}  last: {view['last_error'][:80]}")
    if view["kind"] == "sim":
        lines.extend(SIM_HELP)
    if view.get("progress") is not None:
        lines.append(f"replay {view['progress'] * 100.0:.0f}%")
    return lines
