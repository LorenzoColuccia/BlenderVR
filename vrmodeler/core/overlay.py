import math

from . import (
    deform_lines,
    gizmo_lines,
    knife_lines,
    mathx,
    metro_lines,
    mirror_planes,
    mirror_rings,
    pivot,
    ring_spec,
    shape_lines,
    xform_lines,
)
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
    found = [{"center": brush["center"], "radius": brush["radius"], "state": brush["state"],
              "color": ring_spec.color(brush)}
             for brush in view.get("brushes", ()) if brush["state"] in ring_spec.STATES]
    frame = view.get("mirror")
    return found + mirror_rings.rings(found, frame) if frame else found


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
    for brush in view.get("brushes", ()):
        if "pull" in brush:
            out.append((COLORS["rope"], [brush["center"], brush["pull"]], False))
    for item in view.get("shapes", ()):
        out.append((shape_lines.color(item), shape_lines.lines(item), False))
    for item in view.get("knives", ()):
        out.append((knife_lines.COLORS[item["state"]], knife_lines.lines(item), False))
    for item in (*view.get("spheres", ()), *view.get("balls", ())):
        out.append((deform_lines.COLORS[item["state"]], deform_lines.lines(item), False))
    for item in view.get("rulers", ()):
        out.append((metro_lines.COLORS[item["state"]], metro_lines.lines(item), False))
    for item in view.get("tips", ()):
        out.append((metro_lines.COLORS[item["state"]], metro_lines.tip_lines(item), False))
    for item in view.get("mirror_planes", ()):
        out += mirror_planes.segments(item)
    for item in view.get("xforms", ()):
        out += xform_lines.segments(item)
    for item in view.get("gizmos", ()):
        out += gizmo_lines.segments(item)
    for item in view.get("nav_pivot", ()):
        out += pivot.segments(item)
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
