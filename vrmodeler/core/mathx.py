import math

IDENTITY_Q = (1.0, 0.0, 0.0, 0.0)
ORIGIN = (0.0, 0.0, 0.0)
AIM_FORWARD = (0.0, 0.0, -1.0)
IDENTITY_POSE = (ORIGIN, IDENTITY_Q)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def length(a):
    return math.sqrt(dot(a, a))


def distance(a, b):
    return length(sub(a, b))


def normalize(a):
    size = length(a)
    if size == 0.0:
        return a
    return mul(a, 1.0 / size)


def lerp(a, b, t):
    return add(a, mul(sub(b, a), t))


def q_mul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return (
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    )


def q_conj(q):
    return (q[0], -q[1], -q[2], -q[3])


def q_normalize(q):
    size = math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3])
    if size == 0.0:
        return IDENTITY_Q
    return (q[0] / size, q[1] / size, q[2] / size, q[3] / size)


def q_rotate(q, v):
    w = q[0]
    u = (q[1], q[2], q[3])
    t = mul(cross(u, v), 2.0)
    return add(add(v, mul(t, w)), cross(u, t))


def q_from_axis_angle(axis, angle):
    axis = normalize(axis)
    half = angle * 0.5
    s = math.sin(half)
    return (math.cos(half), axis[0] * s, axis[1] * s, axis[2] * s)


def q_from_axes(x_axis, y_axis, z_axis):
    m00, m10, m20 = x_axis
    m01, m11, m21 = y_axis
    m02, m12, m22 = z_axis
    trace = m00 + m11 + m22
    if trace > 0.0:
        s = math.sqrt(trace + 1.0) * 2.0
        q = (0.25 * s, (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s)
    elif m00 > m11 and m00 > m22:
        s = math.sqrt(1.0 + m00 - m11 - m22) * 2.0
        q = ((m21 - m12) / s, 0.25 * s, (m01 + m10) / s, (m02 + m20) / s)
    elif m11 > m22:
        s = math.sqrt(1.0 + m11 - m00 - m22) * 2.0
        q = ((m02 - m20) / s, (m01 + m10) / s, 0.25 * s, (m12 + m21) / s)
    else:
        s = math.sqrt(1.0 + m22 - m00 - m11) * 2.0
        q = ((m10 - m01) / s, (m02 + m20) / s, (m12 + m21) / s, 0.25 * s)
    return q_normalize(q)


def q_between(a, b):
    a = normalize(a)
    b = normalize(b)
    d = dot(a, b)
    if d < -0.999999:
        axis = cross((1.0, 0.0, 0.0), a)
        if length(axis) < 1e-6:
            axis = cross((0.0, 1.0, 0.0), a)
        return q_from_axis_angle(axis, math.pi)
    c = cross(a, b)
    return q_normalize((1.0 + d, c[0], c[1], c[2]))


def q_look(forward, up=(0.0, 0.0, 1.0)):
    z_axis = normalize(mul(forward, -1.0))
    x_axis = cross(up, z_axis)
    if length(x_axis) < 1e-6:
        x_axis = cross((0.0, 1.0, 0.0), z_axis)
    x_axis = normalize(x_axis)
    y_axis = cross(z_axis, x_axis)
    return q_from_axes(x_axis, y_axis, z_axis)


def q_angle(a, b):
    r = q_mul(q_conj(a), b)
    return 2.0 * math.atan2(math.sqrt(r[1] * r[1] + r[2] * r[2] + r[3] * r[3]), abs(r[0]))


def pose_mul(a, b):
    loc = add(a[0], q_rotate(a[1], b[0]))
    return (loc, q_normalize(q_mul(a[1], b[1])))


def pose_inv(p):
    rot = q_conj(q_normalize(p[1]))
    return (mul(q_rotate(rot, p[0]), -1.0), rot)


def pose_forward(p):
    return q_rotate(p[1], AIM_FORWARD)


def pose_close(a, b, tolerance=1e-5):
    if distance(a[0], b[0]) > tolerance:
        return False
    return q_angle(q_normalize(a[1]), q_normalize(b[1])) <= tolerance * 10.0
