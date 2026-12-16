import math

from . import mathx
from .gizmo_math import AXES, BOX_AT, RING, perpendicular
from .mirror_planes import AXIS_RGB
from .shape_lines import CORNERS, EDGES, disc

ROPE = (1.0, 0.85, 0.2, 0.9)
NEUTRAL = (0.88, 0.88, 0.88)
SHAFT = 0.2
HEAD = 0.8
CONE = 0.055
BOX = 0.05
CENTER = 0.06
RING_POINTS = 40
CONE_POINTS = 8
NORMAL, LIT, DIM = 0.85, 1.0, 0.3
BRIGHTEN = 0.55


def tint(rgb, handle, hover, drag):
    mix = BRIGHTEN if handle == hover else 0.0
    alpha = LIT if handle == hover or handle == drag else NORMAL
    return tuple(c + (1.0 - c) * mix for c in rgb) + (alpha,)


def arrow(axis, size):
    first, second = perpendicular(axis)
    base = mathx.mul(axis, HEAD * size)
    tip = mathx.mul(axis, 1.0 * size)
    out = [mathx.mul(axis, SHAFT * size), base]
    ring = [mathx.add(base, mathx.add(mathx.mul(first, math.cos(2.0 * math.pi * i / CONE_POINTS) * CONE * size),
                                      mathx.mul(second, math.sin(2.0 * math.pi * i / CONE_POINTS) * CONE * size)))
            for i in range(CONE_POINTS)]
    for i, point in enumerate(ring):
        out += [point, ring[(i + 1) % CONE_POINTS], point, tip]
    return out


def cube(center, half):
    out = []
    for a, b in EDGES:
        out += [mathx.add(center, mathx.mul(CORNERS[a], half)), mathx.add(center, mathx.mul(CORNERS[b], half))]
    return out


def around(pivot, coords):
    return [mathx.add(pivot, point) for point in coords]


def handle_lines(handle, pivot, size, axes):
    kind, index = handle
    if kind == "uniform":
        return cube(pivot, CENTER * size)
    axis = axes[index]
    if kind == "move":
        return around(pivot, arrow(axis, size))
    if kind == "scale":
        spot = mathx.add(pivot, mathx.mul(axis, BOX_AT * size))
        stem = [mathx.add(pivot, mathx.mul(axis, 1.0 * size)), mathx.sub(spot, mathx.mul(axis, BOX * size))]
        return stem + cube(spot, BOX * size)
    first, second = perpendicular(axis)
    return disc(pivot, first, second, RING * size, RING_POINTS)


def segments(item):
    colors = item.get("colors") or AXIS_RGB
    pivot, size, axes = item["pivot"], item["size"], item.get("axes") or AXES
    hover, drag = item.get("hover"), item.get("drag")
    out = []
    for handle in item["handles"]:
        if drag is not None and handle != drag:
            continue
        rgb = NEUTRAL if handle[1] is None else colors[handle[1]]
        out.append((tint(rgb, handle, hover, drag), handle_lines(handle, pivot, size, axes), False))
    if drag is not None and item.get("hand") is not None and drag[0] != "move":
        out.append((ROPE, [pivot, item["hand"]], False))
    return out
