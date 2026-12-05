import math

from . import mathx, shape_lines
from .inputs import HANDS, POINTERS

RAY_LENGTH = 4.0
AXIS = 0.04
COLORS = {
    "idle": (0.45, 0.65, 1.0, 0.85),
    "hover": (1.0, 0.85, 0.2, 1.0),
    "held": (0.3, 1.0, 0.45, 1.0),
    "world": (0.85, 0.5, 1.0, 1.0),
    "selected": (1.0, 0.55, 0.15, 0.9),
    "blade_ready": (1.0, 0.65, 0.25, 0.75),
    "blade_armed": (1.0, 0.3, 0.2, 1.0),
    "rope": (0.35, 0.9, 1.0, 0.95),
}
RING_COLORS = {"ready": (0.95, 0.95, 1.0, 1.0), "active": (1.0, 0.35, 0.35, 1.0)}
TICKS = (0.25, 0.5, 0.75)
CIRCLE_SEGMENTS = 32
BOX_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
             (0, 4), (1, 5), (2, 6), (3, 7))
SIM_HELP = (
    "Mouse: point  |  Wheel: push/pull hand  |  Ctrl+Wheel: zoom view",
    "Left click: trigger (select, drag)  |  Right click: grip (near grab)",
    "Ctrl+Z: undo  |  Tab: switch hand  |  M: menu (left hand)  |  Esc: stop simulator",
)


def hand_state(view, side):
    if side in view["held"]:
        return "held"
    if side in view.get("world_hands", ()):
        return "world"
    if side in view["ray"] or side in view["near"]:
        return "hover"
    return "idle"


def hand_lines(hand, scale=1.0, ray=True):
    coords = []
    if ray:
        start = hand.aim[0]
        coords += [start, mathx.add(start, mathx.mul(mathx.pose_forward(hand.aim),
                                                     RAY_LENGTH * scale))]
    size = AXIS * scale
    for axis in ((size, 0.0, 0.0), (0.0, size, 0.0), (0.0, 0.0, size)):
        tip = mathx.add(hand.grip[0], mathx.q_rotate(hand.grip[1], axis))
        coords += [hand.grip[0], tip]
    return coords


CORNER = 0.25


def box_lines(corners):
    coords = []
    for a, b in BOX_EDGES:
        coords += [corners[a], corners[b]]
    return coords


def corner_lines(corners):
    coords = []
    for a, b in BOX_EDGES:
        pa, pb = corners[a], corners[b]
        coords += [pa, mathx.lerp(pa, pb, CORNER), pb, mathx.lerp(pb, pa, CORNER)]
    return coords


def circle_lines(center, radius, axis_a, axis_b):
    coords = []
    previous = None
    for i in range(CIRCLE_SEGMENTS + 1):
        angle = 2.0 * math.pi * i / CIRCLE_SEGMENTS
        point = mathx.add(center, mathx.add(mathx.mul(axis_a, radius * math.cos(angle)),
                                            mathx.mul(axis_b, radius * math.sin(angle))))
        if previous is not None:
            coords += [previous, point]
        previous = point
    return coords


def tangent_axes(normal):
    normal = mathx.normalize(normal)
    helper = (1.0, 0.0, 0.0) if abs(normal[0]) < 0.9 else (0.0, 1.0, 0.0)
    first = mathx.normalize(mathx.cross(normal, helper))
    return first, mathx.cross(normal, first)


def brush_rings(view):
    return [{"center": brush["center"], "radius": brush["radius"], "state": brush["state"],
             "color": RING_COLORS[brush["state"]]}
            for brush in view.get("brushes", ()) if brush["state"] in RING_COLORS]


def blade_point(shape, along, across):
    return mathx.add(shape["origin"], mathx.add(mathx.mul(shape["forward"], along),
                                                mathx.mul(shape["up"], across)))


def blade_lines(shape):
    length, half = shape["length"], shape["half_height"]
    corners = [blade_point(shape, a, b) for a, b in ((0.0, -half), (length, -half),
                                                      (length, half), (0.0, half))]
    coords = []
    for i in range(4):
        coords += [corners[i], corners[(i + 1) % 4]]
    for fraction in TICKS:
        start = blade_point(shape, length * fraction, 0.0)
        coords += [start, mathx.add(start, mathx.mul(shape["normal"], half * 0.3))]
    return coords


def segments(view):
    frame = view["frame"]
    out = []
    for side in HANDS:
        hand = frame.hand(side)
        if hand.active:
            lines = hand_lines(hand, frame.scale(), side in POINTERS)
            out.append((COLORS[hand_state(view, side)], lines, True))
    outline = view.get("outline", "corners")
    for state, corners in view.get("boxes", ()):
        if corners and outline != "off":
            lines = box_lines(corners) if outline == "box" else corner_lines(corners)
            out.append((COLORS[state], lines, True))
    ball = view.get("ball")
    if ball is not None:
        axis_a, axis_b = tangent_axes(mathx.normalize(mathx.sub(frame.head[0], ball[0])))
        out.append((COLORS["hover"], circle_lines(ball[0], ball[1], axis_a, axis_b), False))
    for brush in view.get("brushes", ()):
        if "pull" in brush:
            out.append((COLORS["rope"], [brush["center"], brush["pull"]], False))
    for shape in view.get("blades", ()):
        out.append((COLORS["blade_" + shape["state"]], blade_lines(shape), True))
    for item in view.get("shapes", ()):
        out.append((shape_lines.color(item), shape_lines.lines(item), False))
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
    info = view.get("sculpt")
    if info:
        lines.append("sculpt: radius {:.1f} cm  |  strokes {}  |  dabs {}  |  failed {}".format(
            info["radius_cm"], info["strokes"], info["dabs"], info["failed"]))
    if view["errors"]:
        lines.append(f"errors: {view['errors']}  last: {view['last_error'][:80]}")
    if view["kind"] == "sim":
        lines.extend(SIM_HELP)
    if view.get("progress") is not None:
        lines.append(f"replay {view['progress'] * 100.0:.0f}%")
    return lines
