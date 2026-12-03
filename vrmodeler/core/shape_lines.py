import math
from itertools import pairwise

from . import mathx, shape_path
from .shapes import SQUARE, outline
from .toolstate import SHAPE_SIGNS

COLORS = {"add": (0.35, 1.0, 0.5, 0.95), "subtract": (1.0, 0.4, 0.3, 0.95)}
SEGMENTS = 24
PREVIEW_SEGMENTS = 16
MAX_RINGS = 40
PREVIEW_POINTS = 80
CORNERS = ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1),
           (1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1))
EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
         (0, 4), (1, 5), (2, 6), (3, 7))


def color(item):
    return COLORS[item["sign"] if item["sign"] in SHAPE_SIGNS else SHAPE_SIGNS[0]]


def loop(points):
    coords = []
    for i, point in enumerate(points):
        coords += [point, points[(i + 1) % len(points)]]
    return coords


def disc(center, first, second, radius, count=SEGMENTS):
    return loop([mathx.add(center, mathx.add(mathx.mul(first, radius * math.cos(2.0 * math.pi * i / count)),
                                             mathx.mul(second, radius * math.sin(2.0 * math.pi * i / count))))
                 for i in range(count)])


def stamp(item):
    center, right, up, radius = item["center"], item["right"], item["up"], item["radius"]
    forward = mathx.cross(right, up)
    if item["kind"] == SQUARE:
        corners = [mathx.add(center, mathx.add(mathx.add(mathx.mul(right, x * radius),
                                                         mathx.mul(up, y * radius)),
                                               mathx.mul(forward, z * radius)))
                   for x, y, z in CORNERS]
        return [corners[i] for edge in EDGES for i in edge]
    return (disc(center, right, up, radius) + disc(center, up, forward, radius)
            + disc(center, forward, right, radius))


def section(kind, center, frame, radius):
    u, v, _ = frame
    return loop([mathx.add(center, mathx.add(mathx.mul(u, a), mathx.mul(v, b)))
                 for a, b in outline(kind, radius, PREVIEW_SEGMENTS)])


def sample(points):
    step = max(1, -(-len(points) // PREVIEW_POINTS))
    return points[::step] + ([points[-1]] if (len(points) - 1) % step else [])


def stroke(item):
    path = shape_path.smooth(sample(item["points"]))
    frames = shape_path.frames(path, item["right"], item["up"])
    coords = []
    for a, b in pairwise(path):
        coords += [a, b]
    step = max(1, -(-len(path) // MAX_RINGS))
    for i in sorted(set(range(0, len(path), step)) | {len(path) - 1}):
        coords += section(item["kind"], path[i], frames[i], item["radius"])
    return coords


def lines(item):
    coords = stamp(item)
    if len(item.get("points") or ()) > 1:
        coords += stroke(item)
    return coords
