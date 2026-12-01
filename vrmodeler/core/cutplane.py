import math

from . import mathx

BOX_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
             (0, 4), (1, 5), (2, 6), (3, 7))
SAME_POINT = 1e-9


def side(point, origin, normal):
    return mathx.dot(mathx.sub(point, origin), normal)


def crossing(a, b, da, db):
    return mathx.lerp(a, b, da / (da - db))


def section(corners, origin, normal, forward, up):
    points = []
    for i, j in BOX_EDGES:
        a, b = corners[i], corners[j]
        da, db = side(a, origin, normal), side(b, origin, normal)
        if (da > 0.0) != (db > 0.0):
            point = crossing(a, b, da, db)
            if all(mathx.distance(point, p) > SAME_POINT for p in points):
                points.append(point)
    if len(points) < 3:
        return []
    center = mathx.mul(sum_points(points), 1.0 / len(points))

    def angle(point):
        offset = mathx.sub(point, center)
        return math.atan2(mathx.dot(offset, up), mathx.dot(offset, forward))

    return sorted(points, key=angle)


def sum_points(points):
    total = mathx.ORIGIN
    for point in points:
        total = mathx.add(total, point)
    return total


def affected_edges(corners, origin, normal):
    coords = []
    for i, j in BOX_EDGES:
        a, b = corners[i], corners[j]
        da, db = side(a, origin, normal), side(b, origin, normal)
        if da > 0.0 and db > 0.0:
            coords += [a, b]
        elif da > 0.0 or db > 0.0:
            cut = crossing(a, b, da, db)
            coords += [a, cut] if da > 0.0 else [cut, b]
    return coords
