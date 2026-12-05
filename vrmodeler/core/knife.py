import math
from itertools import pairwise

from . import knife_plane, mathx, shape_path, silhouette

MIN_LENGTH = 0.04
SPACING = 0.008
TOLERANCE = 0.004
MAX_VERTICES = 120
CLOSE_FRACTION = 0.2
CLOSE_MIN = 6
TIP_POINTS = 3
STRAIGHT = 0.002
DEGENERATE = 1e-9
FLAT = 1e-4


def length_of(points):
    return sum(mathx.distance(a, b) for a, b in pairwise(points))


def prepare(points, scale):
    spaced = [points[0]]
    for point in points[1:]:
        if mathx.distance(point, spaced[-1]) >= 0.5 * SPACING * scale:
            spaced.append(point)
    path = shape_path.smooth(spaced)
    tolerance = TOLERANCE * scale
    path = shape_path.simplify(path, tolerance)
    while len(path) > MAX_VERTICES:
        tolerance *= 1.5
        path = shape_path.simplify(path, tolerance)
    return path


def plane_of(points, hint, scale):
    return knife_plane.fit(points, hint, STRAIGHT * scale)


def is_closed(flat):
    gap = math.dist(flat[0], flat[-1])
    size = sum(math.dist(a, b) for a, b in pairwise(flat))
    return len(flat) >= CLOSE_MIN and gap <= CLOSE_FRACTION * size


def direction(flat, end):
    count = min(TIP_POINTS, len(flat) - 1)
    a, b = (flat[-1 - count], flat[-1]) if end else (flat[count], flat[0])
    size = math.dist(a, b) or 1.0
    return ((b[0] - a[0]) / size, (b[1] - a[1]) / size)


def push(point, step, distance):
    return (point[0] + step[0] * distance, point[1] + step[1] * distance)


def half_plane(flat, reach, sign):
    start = push(flat[0], direction(flat, False), reach)
    end = push(flat[-1], direction(flat, True), reach)
    chord = (end[0] - start[0], end[1] - start[1])
    size = math.hypot(*chord) or 1.0
    side = (-chord[1] / size * sign, chord[0] / size * sign)
    return [start] + flat[1:-1] + [end, push(end, side, reach), push(start, side, reach)]


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def clean(ring):
    out = list(ring)
    changed = True
    while changed and len(out) > 3:
        changed = False
        for index in range(len(out)):
            a, b, c = out[index - 1], out[index], out[(index + 1) % len(out)]
            scale = (math.dist(a, b) * math.dist(b, c)) or 1.0
            if math.dist(a, b) < DEGENERATE or abs(turn(a, b, c)) < FLAT * scale:
                del out[index]
                changed = True
                break
    return out


def on_segment(a, b, p):
    return (min(a[0], b[0]) - 1e-12 <= p[0] <= max(a[0], b[0]) + 1e-12
            and min(a[1], b[1]) - 1e-12 <= p[1] <= max(a[1], b[1]) + 1e-12)


def crossing(a, b, c, d):
    d1, d2, d3, d4 = turn(a, b, c), turn(a, b, d), turn(c, d, a), turn(c, d, b)
    if d1 * d2 < 0.0 and d3 * d4 < 0.0:
        return True
    return any(abs(value) < 1e-12 and on_segment(*ends, point)
               for value, ends, point in ((d1, (a, b), c), (d2, (a, b), d),
                                          (d3, (c, d), a), (d4, (c, d), b)))


def simple(ring):
    count = len(ring)
    for i in range(count):
        for j in range(i + 2, count):
            if i == 0 and j == count - 1:
                continue
            if crossing(ring[i], ring[(i + 1) % count], ring[j], ring[(j + 1) % count]):
                return False
    return True


def outline(flat, reach, closed):
    if closed:
        ring = clean(flat[:-1] if math.dist(flat[0], flat[-1]) < DEGENERATE else flat)
        return ring if len(ring) >= 3 and simple(ring) else None
    for sign in (1.0, -1.0):
        ring = clean(half_plane(flat, reach, sign))
        if len(ring) >= 3 and simple(ring):
            return ring
    return None


def prism(ring, center, normal, axes, depth):
    if silhouette.area(ring) < 0.0:
        ring = list(reversed(ring))
    count = len(ring)
    flat = [knife_plane.lift(point, center, axes) for point in ring]
    low, high = mathx.mul(normal, -depth), mathx.mul(normal, depth)
    vertices = [mathx.add(p, low) for p in flat] + [mathx.add(p, high) for p in flat]
    faces = [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
    index = {point: i for i, point in enumerate(ring)}
    corners = silhouette.triangulate(ring)
    if len(corners) != 3 * (count - 2) or len(index) != count:
        return None
    for a, b, c in zip(corners[0::3], corners[1::3], corners[2::3], strict=True):
        ia, ib, ic = index[a], index[b], index[c]
        faces += [(count + ia, count + ib, count + ic), (ic, ib, ia)]
    return {"vertices": vertices, "faces": faces, "smooth": False}


def cutter(points, hint, reach, scale=1.0):
    path = prepare(points, scale)
    if len(path) < 2 or length_of(path) < MIN_LENGTH * scale:
        return None, "Draw a longer curve"
    center, normal, axes = plane_of(path, hint, scale)
    flat = knife_plane.flatten(path, center, axes)
    ring = outline(flat, reach, is_closed(flat))
    if ring is None:
        return None, "Draw a simpler curve"
    shape = prism(ring, center, normal, axes, reach)
    return (shape, None) if shape is not None else (None, "Draw a simpler curve")
