import math

from . import mathx, xform_math

AXES = tuple(xform_math.AXES[name] for name in "xyz")
LENGTH = 0.18
RING = 0.5
HEAD = (0.8, 1.1)
BOX_AT = 1.35
PICK = 0.22
EPSILON = 1e-9
HANDLES = (tuple(("scale", i) for i in range(3)) + (("uniform", None),)
           + tuple(("move", i) for i in range(3)) + tuple(("rotate", i) for i in range(3)))


def axis_of(handle):
    return None if handle is None or handle[1] is None else AXES[handle[1]]


def segment_distance(point, start, end):
    line = mathx.sub(end, start)
    t = max(0.0, min(1.0, mathx.dot(mathx.sub(point, start), line) / mathx.dot(line, line)))
    return mathx.length(mathx.sub(point, mathx.add(start, mathx.mul(line, t))))


def distance(handle, point, pivot, size):
    kind, index = handle
    rel = mathx.sub(point, pivot)
    if kind == "uniform":
        return mathx.length(rel)
    axis = AXES[index]
    if kind == "move":
        return segment_distance(rel, mathx.mul(axis, HEAD[0] * size), mathx.mul(axis, HEAD[1] * size))
    if kind == "scale":
        return mathx.length(mathx.sub(rel, mathx.mul(axis, BOX_AT * size)))
    along = mathx.dot(rel, axis)
    flat = mathx.length(mathx.sub(rel, mathx.mul(axis, along)))
    return math.hypot(along, flat - RING * size)


def pick(point, pivot, size):
    best, found = PICK * size, None
    for handle in HANDLES:
        reach = distance(handle, point, pivot, size)
        if reach < best:
            best, found = reach, handle
    return found


def flat(vector, axis):
    return mathx.sub(vector, mathx.mul(axis, mathx.dot(vector, axis)))


def signed_angle(axis, first, second):
    a, b = flat(first, axis), flat(second, axis)
    if mathx.length(a) < EPSILON or mathx.length(b) < EPSILON:
        return 0.0
    return math.atan2(mathx.dot(mathx.cross(a, b), axis), mathx.dot(a, b))


def label(handle, offset=None, angle=0.0, factor=1.0):
    if handle[0] == "move":
        return xform_math.text("move", offset)
    if handle[0] == "rotate":
        return f"Rotate {math.degrees(angle):.0f} deg"
    return xform_math.text("scale", factor=factor)
