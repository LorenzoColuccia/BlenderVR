import math

ARC_STEPS = 6


def corner_arc(prev, corner, following, steps=ARC_STEPS):
    x0, y0, _ = prev
    x1, y1, radius = corner
    x2, y2, _ = following
    din = (x1 - x0, y1 - y0)
    dout = (x2 - x1, y2 - y1)
    lin, lout = math.hypot(*din), math.hypot(*dout)
    ux, uy = din[0] / lin, din[1] / lin
    vx, vy = dout[0] / lout, dout[1] / lout
    start = (x1 - ux * radius, y1 - uy * radius)
    if radius <= 0.0:
        return [(x1, y1)]
    turn = 1.0 if ux * vy - uy * vx > 0.0 else -1.0
    centre = (start[0] - uy * radius * turn, start[1] + ux * radius * turn)
    first = math.atan2(start[1] - centre[1], start[0] - centre[0])
    return [(centre[0] + radius * math.cos(first + turn * math.pi / 2.0 * i / steps),
             centre[1] + radius * math.sin(first + turn * math.pi / 2.0 * i / steps))
            for i in range(steps + 1)]


def rounded_path(corners):
    count = len(corners)
    points = []
    for index in range(count):
        points += corner_arc(corners[index - 1], corners[index], corners[(index + 1) % count])
    return points


def rect_corners(rect, radius):
    x0, y0, x1, y1 = rect
    return [(x0, y1, radius), (x0, y0, radius), (x1, y0, radius), (x1, y1, radius)]


def area(points):
    total = 0.0
    for index, (x0, y0) in enumerate(points):
        x1, y1 = points[(index + 1) % len(points)]
        total += x0 * y1 - x1 * y0
    return total / 2.0


def inside_triangle(point, a, b, c):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    first, second, third = side(a, b, point), side(b, c, point), side(c, a, point)
    return first >= -1e-12 and second >= -1e-12 and third >= -1e-12


def triangulate(points):
    ring = list(points) if area(points) > 0.0 else list(reversed(points))
    out = []
    guard = len(ring) * len(ring)
    while len(ring) > 3 and guard > 0:
        guard -= 1
        for index in range(len(ring)):
            a, b, c = ring[index - 1], ring[index], ring[(index + 1) % len(ring)]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-14:
                continue
            others = [p for p in ring if p not in (a, b, c)]
            if any(inside_triangle(p, a, b, c) for p in others):
                continue
            out += [a, b, c]
            del ring[index]
            break
        else:
            break
    if len(ring) == 3:
        out += ring
    return out


def stroke(points, width):
    half = width / 2.0
    count = len(points)
    normals = []
    for index in range(count):
        x0, y0 = points[index]
        x1, y1 = points[(index + 1) % count]
        length = math.hypot(x1 - x0, y1 - y0) or 1.0
        normals.append((-(y1 - y0) / length * half, (x1 - x0) / length * half))
    out = []
    for index in range(count):
        p, q = points[index], points[(index + 1) % count]
        nx, ny = normals[index]
        a, b = (p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny)
        c, d = (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)
        out += [a, b, c, a, c, d]
        mx, my = normals[index - 1]
        for sign in (1.0, -1.0):
            out += [p, (p[0] + sign * mx, p[1] + sign * my), (p[0] + sign * nx, p[1] + sign * ny)]
    return out


def fan(points):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    out = []
    for index, point in enumerate(points):
        out += [(cx, cy), point, points[(index + 1) % len(points)]]
    return out


def contains(points, point):
    x, y = point[0], point[1]
    inside = False
    for index, (x0, y0) in enumerate(points):
        x1, y1 = points[(index + 1) % len(points)]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside
