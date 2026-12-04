import math


def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]


def bar(ax, ay, bx, by, half):
    dx, dy = bx - ax, by - ay
    size = (dx * dx + dy * dy) ** 0.5 or 1.0
    nx, ny = -dy / size * half, dx / size * half
    return [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny),
            (ax + nx, ay + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]


def ring(cx, cy, inner, outer, start=0.0, end=360.0, steps=24):
    tris = []
    for i in range(steps):
        a0 = math.radians(start + (end - start) * i / steps)
        a1 = math.radians(start + (end - start) * (i + 1) / steps)
        p = [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in
             ((inner, a0), (outer, a0), (outer, a1), (inner, a1))]
        tris += [p[0], p[1], p[2], p[0], p[2], p[3]]
    return tris


def teeth(cx, cy, inner, outer, count=8, width=0.09):
    out = []
    for i in range(count):
        a = 2.0 * math.pi * i / count
        out += bar(cx + inner * math.cos(a), cy + inner * math.sin(a),
                   cx + outer * math.cos(a), cy + outer * math.sin(a), width)
    return out


def turn(points, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(0.5 + (x - 0.5) * c - (y - 0.5) * s, 0.5 + (x - 0.5) * s + (y - 0.5) * c)
            for x, y in points]


def upright(x, y):
    return x / 48.0, 1.0 - y / 48.0


def brush_shape():
    handle = ring(24.0 / 48.0, 1.0 - 6.0 / 48.0, 0.0, 5.0 / 48.0, steps=14)
    handle += quad(19.0 / 48.0, 1.0 - 18.0 / 48.0, 29.0 / 48.0, 1.0 - 6.0 / 48.0)
    top, bottom, left, right = 19.5, 26.5, 18.0, 30.0
    edge = 3.0
    ferrule = [box(*upright(left, top), *upright(right, top + edge)),
               box(*upright(left, bottom - edge), *upright(right, bottom)),
               box(*upright(left, top), *upright(left + edge, bottom)),
               box(*upright(right - edge, top), *upright(right, bottom))]
    points = [upright(19.5, 28.5), upright(28.5, 28.5), upright(27.8, 36.0), upright(24.0, 45.0),
              upright(20.2, 36.0)]
    centre = upright(24.0, 34.0)
    bristles = []
    for index, point in enumerate(points):
        bristles += [centre, point, points[(index + 1) % len(points)]]
    shapes = handle + [p for part in ferrule for p in part] + bristles
    return turn(shapes, -45.0)


def box(xa, ya, xb, yb):
    return quad(min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))


def brackets(lo, hi, half):
    out = []
    for x, sx in ((lo, 1.0), (hi, -1.0)):
        for y, sy in ((lo, 1.0), (hi, -1.0)):
            out += box(x, y, x + sx * 0.28, y + sy * half) + box(x, y, x + sx * half, y + sy * 0.28)
    return out


def collection_shape():
    lid = box(0.12, 0.66, 0.88, 0.84)
    body = quad(0.18, 0.18, 0.82, 0.24) + quad(0.18, 0.18, 0.24, 0.62) \
        + quad(0.76, 0.18, 0.82, 0.62) + quad(0.18, 0.56, 0.82, 0.62)
    return lid + body + quad(0.4, 0.4, 0.6, 0.47)


def camera_shape():
    return (quad(0.14, 0.3, 0.62, 0.7) + [(0.62, 0.5), (0.88, 0.72), (0.88, 0.28)])


def light_shape():
    rays = [p for i in range(8) for p in bar(0.5 + 0.26 * math.cos(i * math.pi / 4),
                                             0.5 + 0.26 * math.sin(i * math.pi / 4),
                                             0.5 + 0.4 * math.cos(i * math.pi / 4),
                                             0.5 + 0.4 * math.sin(i * math.pi / 4), 0.04)]
    return ring(0.5, 0.5, 0.0, 0.18, steps=16) + rays


def empty_shape():
    return (bar(0.5, 0.15, 0.5, 0.85, 0.05) + bar(0.15, 0.5, 0.85, 0.5, 0.05)
            + [(0.5, 0.9), (0.4, 0.76), (0.6, 0.76)] + [(0.9, 0.5), (0.76, 0.4), (0.76, 0.6)])


def render_shape():
    return (quad(0.1, 0.28, 0.74, 0.72) + [(0.74, 0.5), (0.9, 0.62), (0.9, 0.38)]
            + ring(0.34, 0.5, 0.0, 0.1, steps=10))


def render_off_shape():
    return render_shape() + bar(0.12, 0.8, 0.88, 0.2, 0.05)


GLYPHS = {
    "vert": quad(0.38, 0.38, 0.62, 0.62),
    "edge": bar(0.22, 0.22, 0.78, 0.78, 0.07),
    "face": quad(0.24, 0.24, 0.76, 0.76),
    "eye": [(0.1, 0.5), (0.5, 0.78), (0.9, 0.5), (0.1, 0.5), (0.9, 0.5), (0.5, 0.22)],
    "eye_off": bar(0.12, 0.45, 0.88, 0.45, 0.05) + bar(0.3, 0.45, 0.24, 0.3, 0.04)
               + bar(0.5, 0.45, 0.5, 0.28, 0.04) + bar(0.7, 0.45, 0.76, 0.3, 0.04),
    "up": [(0.25, 0.35), (0.75, 0.35), (0.5, 0.7)],
    "down": [(0.25, 0.65), (0.5, 0.3), (0.75, 0.65)],
    "right": [(0.35, 0.25), (0.7, 0.5), (0.35, 0.75)],
    "left": [(0.65, 0.25), (0.65, 0.75), (0.3, 0.5)],
    "folder": quad(0.12, 0.2, 0.88, 0.72) + quad(0.12, 0.72, 0.45, 0.8),
    "picture": quad(0.15, 0.2, 0.85, 0.24) + quad(0.15, 0.76, 0.85, 0.8) + quad(0.15, 0.2, 0.19, 0.8)
               + quad(0.81, 0.2, 0.85, 0.8) + [(0.22, 0.27), (0.45, 0.6), (0.62, 0.27)]
               + [(0.5, 0.27), (0.66, 0.48), (0.78, 0.27)],
    "remove": bar(0.28, 0.28, 0.72, 0.72, 0.06) + bar(0.28, 0.72, 0.72, 0.28, 0.06),
    "apply": bar(0.22, 0.5, 0.42, 0.3, 0.06) + bar(0.42, 0.3, 0.8, 0.72, 0.06),
    "plus": quad(0.45, 0.22, 0.55, 0.78) + quad(0.22, 0.45, 0.78, 0.55),
    "mask": ring(0.5, 0.5, 0.24, 0.32) + ring(0.5, 0.5, 0.0, 0.24, 90.0, 270.0, 12),
    "mesh": bar(0.2, 0.25, 0.8, 0.25, 0.04) + bar(0.8, 0.25, 0.5, 0.8, 0.04)
            + bar(0.5, 0.8, 0.2, 0.25, 0.04) + quad(0.14, 0.19, 0.26, 0.31)
            + quad(0.74, 0.19, 0.86, 0.31) + quad(0.44, 0.74, 0.56, 0.86),
    "object": quad(0.2, 0.2, 0.8, 0.27) + quad(0.2, 0.73, 0.8, 0.8) + quad(0.2, 0.2, 0.27, 0.8)
              + quad(0.73, 0.2, 0.8, 0.8) + quad(0.38, 0.38, 0.62, 0.62),
    "wrench": bar(0.22, 0.22, 0.6, 0.6, 0.08) + ring(0.66, 0.66, 0.1, 0.2, 100.0, 350.0, 14),
    "gear": ring(0.5, 0.5, 0.14, 0.27) + teeth(0.5, 0.5, 0.22, 0.4),
    "look": ring(0.5, 0.5, 0.3, 0.38) + ring(0.5, 0.5, 0.16, 0.24, 110.0, 200.0, 8),
    "mode_object": brackets(0.1, 0.9, 0.07) + quad(0.3, 0.3, 0.7, 0.7),
    "mode_edit": quad(0.2, 0.2, 0.8, 0.26) + quad(0.2, 0.74, 0.8, 0.8) + quad(0.2, 0.2, 0.26, 0.8)
                 + quad(0.74, 0.2, 0.8, 0.8) + quad(0.08, 0.08, 0.3, 0.3)
                 + quad(0.08, 0.7, 0.3, 0.92) + quad(0.7, 0.08, 0.92, 0.3)
                 + quad(0.64, 0.64, 0.94, 0.94),
    "mode_sculpt": brush_shape(),
    "collection": collection_shape(),
    "object_camera": camera_shape(),
    "object_light": light_shape(),
    "object_empty": empty_shape(),
    "render": render_shape(),
    "render_off": render_off_shape(),
    "grid": [p for i in range(3) for j in range(3)
             for p in quad(0.12 + i * 0.27, 0.12 + j * 0.27, 0.32 + i * 0.27, 0.32 + j * 0.27)],
}

for _tag in ("01", "02", "03", "04", "05", "06", "07", "08"):
    GLYPHS["collection_" + _tag] = GLYPHS["collection"]


def triangles(name):
    return GLYPHS.get(name, [])
