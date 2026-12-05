import math

from . import mathx

AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
MIN_FACTOR = 0.05
MIN_REFERENCE = 0.1
EPSILON = 1e-9
UP = (0.0, 0.0, 1.0)


def axis_vector(name):
    return AXES.get(name)


def center(points):
    count = max(1, len(points))
    total = (0.0, 0.0, 0.0)
    for point in points:
        total = mathx.add(total, point)
    return mathx.mul(total, 1.0 / count)


def move_offset(start, now, axis):
    delta = mathx.sub(now, start)
    return delta if axis is None else mathx.mul(axis, mathx.dot(delta, axis))


def twist(rotation, axis):
    along = mathx.dot(rotation[1:], axis)
    if rotation[0] * rotation[0] + along * along < EPSILON:
        return mathx.IDENTITY_Q
    return mathx.q_normalize((rotation[0],) + tuple(mathx.mul(axis, along)))


def rotation_offset(start, now, axis):
    delta = mathx.q_mul(now, mathx.q_conj(start))
    return delta if axis is None else twist(delta, axis)


def scale_factor(pivot, start, now, axis):
    arm = mathx.sub(start, pivot)
    if axis is None:
        reach, direction = mathx.length(arm), arm
    else:
        sign = 1.0 if mathx.dot(arm, axis) >= 0.0 else -1.0
        reach, direction = abs(mathx.dot(arm, axis)), mathx.mul(axis, sign)
    unit = mathx.normalize(direction) if mathx.length(direction) > EPSILON else UP
    growth = mathx.dot(mathx.sub(now, start), unit)
    return max(MIN_FACTOR, 1.0 + growth / max(reach, MIN_REFERENCE))


def local_axis(rotation, axis):
    return max(range(3), key=lambda i: abs(mathx.dot(
        mathx.q_rotate(rotation, tuple(1.0 if j == i else 0.0 for j in range(3))), axis)))


def moved(items, offset):
    return [(name, mathx.add(pose[0], offset), pose[1], scale) for name, pose, scale in items]


def rotated(items, pivot, delta):
    return [(name, mathx.add(pivot, mathx.q_rotate(delta, mathx.sub(pose[0], pivot))),
             mathx.q_normalize(mathx.q_mul(delta, pose[1])), scale) for name, pose, scale in items]


def scaled(items, pivot, factor, axis):
    out = []
    for name, pose, scale in items:
        arm = mathx.sub(pose[0], pivot)
        if axis is None:
            arm, size = mathx.mul(arm, factor), tuple(s * factor for s in scale)
        else:
            arm = mathx.add(arm, mathx.mul(axis, mathx.dot(arm, axis) * (factor - 1.0)))
            index = local_axis(pose[1], axis)
            size = tuple(s * factor if i == index else s for i, s in enumerate(scale))
        out.append((name, mathx.add(pivot, arm), pose[1], size))
    return out


def angle_of(rotation):
    return math.degrees(2.0 * math.acos(min(1.0, abs(rotation[0]))))


def text(mode, offset=None, rotation=None, factor=1.0):
    if mode == "move":
        return f"Move {mathx.length(offset) * 100.0:.1f} cm"
    if mode == "rotate":
        return f"Rotate {angle_of(rotation):.0f} deg"
    return f"Scale x{factor:.2f}"
