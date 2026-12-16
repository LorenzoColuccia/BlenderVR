import math

from . import mathx, xform_math

AXES = tuple(xform_math.AXES[name] for name in "xyz")
LENGTH = 0.18
RING = 0.5
SHAFT = (0.3, 1.1)
BOX_AT = 1.35
PICK = 0.25
REACH = 100.0
RING_SAMPLES = 32
MIN_DENOM = 0.04
MIN_FACING = 0.15
MIN_ARM = 0.3
EPSILON = 1e-9
HANDLES = (tuple(("scale", i) for i in range(3)) + (("uniform", None),)
           + tuple(("move", i) for i in range(3)) + tuple(("rotate", i) for i in range(3)))


def axis_of(handle, axes=AXES):
    return None if handle is None or handle[1] is None else axes[handle[1]]


def perpendicular(axis):
    other = min(AXES, key=lambda world: abs(mathx.dot(world, axis)))
    first = mathx.normalize(mathx.cross(axis, other))
    return first, mathx.cross(axis, first)


def frame(rotation):
    return tuple(mathx.q_rotate(rotation, axis) for axis in AXES)


def ray_point_distance(origin, direction, point):
    reach = max(0.0, mathx.dot(mathx.sub(point, origin), direction))
    return mathx.length(mathx.sub(point, mathx.add(origin, mathx.mul(direction, reach))))


def clamp(value):
    return max(0.0, min(1.0, value))


def ray_segment_distance(origin, direction, start, end):
    first = mathx.mul(direction, REACH)
    second = mathx.sub(end, start)
    gap = mathx.sub(origin, start)
    a, e = mathx.dot(first, first), mathx.dot(second, second)
    f, c, b = mathx.dot(second, gap), mathx.dot(first, gap), mathx.dot(first, second)
    denom = a * e - b * b
    s = clamp((b * f - c * e) / denom) if denom > EPSILON else 0.0
    t = (b * s + f) / e
    if t < 0.0:
        t, s = 0.0, clamp(-c / a)
    elif t > 1.0:
        t, s = 1.0, clamp((b - c) / a)
    near = mathx.add(origin, mathx.mul(first, s))
    return mathx.length(mathx.sub(near, mathx.add(start, mathx.mul(second, t))))


def ring_points(axis, pivot, size):
    first, second = perpendicular(axis)
    return [mathx.add(pivot, mathx.add(mathx.mul(first, math.cos(2.0 * math.pi * i / RING_SAMPLES) * RING * size),
                                       mathx.mul(second, math.sin(2.0 * math.pi * i / RING_SAMPLES) * RING * size)))
            for i in range(RING_SAMPLES)]


def distance(handle, origin, direction, pivot, size, axes=AXES):
    kind, index = handle
    if kind == "uniform":
        return ray_point_distance(origin, direction, pivot)
    axis = axes[index]
    if kind == "scale":
        return ray_point_distance(origin, direction, mathx.add(pivot, mathx.mul(axis, BOX_AT * size)))
    if kind == "move":
        return ray_segment_distance(origin, direction, mathx.add(pivot, mathx.mul(axis, SHAFT[0] * size)),
                                    mathx.add(pivot, mathx.mul(axis, SHAFT[1] * size)))
    return min(ray_point_distance(origin, direction, point) for point in ring_points(axis, pivot, size))


def pick(origin, direction, pivot, size, axes=AXES):
    best, found = PICK * size, None
    for handle in HANDLES:
        reach = distance(handle, origin, direction, pivot, size, axes)
        if reach < best:
            best, found = reach, handle
    return found


def axis_param(origin, direction, pivot, axis):
    b = mathx.dot(axis, direction)
    denom = 1.0 - b * b
    if denom < MIN_DENOM:
        return None
    gap = mathx.sub(pivot, origin)
    return (b * mathx.dot(direction, gap) - mathx.dot(axis, gap)) / denom


def plane_hit(origin, direction, point, normal):
    facing = mathx.dot(direction, normal)
    if abs(facing) < MIN_FACING:
        return None
    reach = mathx.dot(mathx.sub(point, origin), normal) / facing
    return None if reach < 0.0 else mathx.add(origin, mathx.mul(direction, reach))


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
