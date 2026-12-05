import math
from itertools import pairwise

from . import mathx, shape_path
from .toolstate import SHAPE_KINDS

ROUND, SQUARE = SHAPE_KINDS
SEGMENTS = 24
CAP_RINGS = 6


def outline(kind, radius, segments=SEGMENTS):
    if kind == SQUARE:
        return [(radius, radius), (-radius, radius), (-radius, -radius), (radius, -radius)]
    return [(radius * math.cos(2.0 * math.pi * i / segments),
             radius * math.sin(2.0 * math.pi * i / segments)) for i in range(segments)]


def cap_angles():
    return [0.5 * math.pi * k / (CAP_RINGS + 1) for k in range(CAP_RINGS, 0, -1)]


def beyond(point, frame, distance):
    return mathx.add(point, mathx.mul(frame[2], distance))


def ring_specs(kind, points, frames, radius):
    first, last = frames[0], frames[-1]
    if kind == SQUARE:
        inner = [(p, f, 1.0) for p, f in zip(points[1:-1], frames[1:-1])]
        return ([(beyond(points[0], first, -radius), first, 1.0)] + inner
                + [(beyond(points[-1], last, radius), last, 1.0)])
    return ([(beyond(points[0], first, -radius * math.sin(a)), first, math.cos(a))
             for a in cap_angles()]
            + [(p, f, 1.0) for p, f in zip(points, frames)]
            + [(beyond(points[-1], last, radius * math.sin(a)), last, math.cos(a))
               for a in reversed(cap_angles())])


def tube(kind, points, frames, radius, segments=SEGMENTS):
    shape = outline(kind, radius, segments)
    count = len(shape)
    vertices, rings = [], []
    for center, (u, v, _), scale in ring_specs(kind, points, frames, radius):
        rings.append(list(range(len(vertices), len(vertices) + count)))
        vertices += [mathx.add(center, mathx.add(mathx.mul(u, a * scale), mathx.mul(v, b * scale)))
                     for a, b in shape]
    faces = []
    for a, b in pairwise(rings):
        faces += [(a[j], a[(j + 1) % count], b[(j + 1) % count], b[j]) for j in range(count)]
    if kind == SQUARE:
        faces += [tuple(reversed(rings[0])), tuple(rings[-1])]
    else:
        first, last = len(vertices), len(vertices) + 1
        vertices += [beyond(points[0], frames[0], -radius), beyond(points[-1], frames[-1], radius)]
        for j in range(count):
            k = (j + 1) % count
            faces += [(rings[0][k], rings[0][j], first), (rings[-1][j], rings[-1][k], last)]
    return {"vertices": vertices, "faces": faces, "smooth": kind == ROUND}


def build(kind, points, right, up, radius):
    path = shape_path.simplify(shape_path.smooth(shape_path.thin(points)),
                               shape_path.SIMPLIFY * radius)
    return tube(kind, path, shape_path.frames(path, right, up), radius)
