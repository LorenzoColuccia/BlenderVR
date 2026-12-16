import math

from . import mathx

IDENTITY = (mathx.ORIGIN, mathx.IDENTITY_Q, 1.0)
MIN_SPAN = 1e-3


def sim_apply(sim, point):
    loc, rot, scale = sim
    return mathx.add(loc, mathx.q_rotate(rot, mathx.mul(point, scale)))


def sim_compose(a, b):
    la, ra, sa = a
    lb, rb, sb = b
    loc = mathx.add(la, mathx.q_rotate(ra, mathx.mul(lb, sa)))
    return (loc, mathx.q_normalize(mathx.q_mul(ra, rb)), sa * sb)


def sim_inverse(sim):
    loc, rot, scale = sim
    inv_rot = mathx.q_conj(rot)
    return (mathx.mul(mathx.q_rotate(inv_rot, loc), -1.0 / scale), inv_rot, 1.0 / scale)


def yaw(angle):
    return mathx.q_from_axis_angle((0.0, 0.0, 1.0), angle)


def yaw_of(q):
    angle = 2.0 * math.atan2(q[3], q[0])
    if angle > math.pi:
        return angle - 2.0 * math.pi
    return angle + 2.0 * math.pi if angle <= -math.pi else angle


def heading(v):
    return math.atan2(v[1], v[0])


def one_hand(anchor, current):
    return (mathx.sub(anchor, current), mathx.IDENTITY_Q, 1.0)


def two_hands(a0, b0, a, b, min_ratio=0.0, max_ratio=math.inf):
    span = mathx.distance(a, b)
    ratio = mathx.distance(a0, b0) / span if span > MIN_SPAN else 1.0
    ratio = min(max(ratio, min_ratio), max_ratio)
    flat0 = (b0[0] - a0[0], b0[1] - a0[1])
    flat = (b[0] - a[0], b[1] - a[1])
    angle = 0.0
    if math.hypot(*flat0) > MIN_SPAN and math.hypot(*flat) > MIN_SPAN:
        angle = heading(flat0) - heading(flat)
    rot = yaw(angle)
    mid0 = mathx.lerp(a0, b0, 0.5)
    mid = mathx.lerp(a, b, 0.5)
    return (mathx.sub(mid0, mathx.q_rotate(rot, mathx.mul(mid, ratio))), rot, ratio)


def turn_around(point, angle):
    rot = yaw(angle)
    return (mathx.sub(point, mathx.q_rotate(rot, point)), rot, 1.0)
