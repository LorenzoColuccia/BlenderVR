from . import mathx, sheet

AXIS_RGB = ((1.0, 0.2, 0.3216), (0.5451, 0.8627, 0.0), (0.1569, 0.5647, 1.0))
NAMES = ("X", "Y", "Z")
PLANE_ALPHA = {True: 0.3, False: 0.07}
LINE_ALPHA = {True: 1.0, False: 0.4}
EDGE_ALPHA = {True: 0.85, False: 0.2}
MIN_SIZE = 0.12
EXTENT = 0.75
PAD = 1.15
ALONG = 16


def colors(item):
    found = item.get("colors")
    return tuple(found) if found else AXIS_RGB


def stored(data):
    axes = data.get("mirror_axes", data.get("mirror_planes", False))
    return bool(axes), bool(data.get("mirror_halo", True))


def look(item, axis):
    lit = bool(item["on"][axis]) and item.get("halo", True)
    if lit or item.get("fixed", True):
        return lit
    return None


def plane_axes(axis):
    return (axis + 1) % 3, (axis + 2) % 3


def triangles(item, axis):
    along, across = plane_axes(axis)
    size = item["size"]
    steps = [-1.0 + 2.0 * i / ALONG for i in range(ALONG + 1)]
    points = [mathx.add(item["origin"], mathx.mul(item["axes"][along], size * s)) for s in steps]
    return sheet.ribbon(points, item["axes"][across], size, [sheet.fade(abs(s)) for s in steps])


def planes(item):
    out = []
    for axis in range(3):
        lit = look(item, axis)
        if lit is not None:
            out.append((colors(item)[axis], PLANE_ALPHA[lit], triangles(item, axis)))
    return out


def corners(item, axis):
    along, across = plane_axes(axis)
    first = mathx.mul(item["axes"][along], item["size"])
    second = mathx.mul(item["axes"][across], item["size"])
    return [mathx.add(item["origin"], mathx.add(mathx.mul(first, a), mathx.mul(second, b)))
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def edges(item, axis):
    found = corners(item, axis)
    return [point for i in range(4) for point in (found[i], found[(i + 1) % 4])]


def segments(item):
    out = []
    reach = item["size"] * PAD
    for axis in range(3):
        lit = look(item, axis)
        if lit is not None:
            direction = mathx.mul(item["axes"][axis], reach)
            ends = [mathx.sub(item["origin"], direction), mathx.add(item["origin"], direction)]
            out.append((colors(item)[axis] + (LINE_ALPHA[lit],), ends, False))
    for axis in range(3):
        lit = look(item, axis)
        if lit is not None:
            out.append((colors(item)[axis] + (EDGE_ALPHA[lit],), edges(item, axis), False))
    return out


def size_of(dimensions):
    return max(MIN_SIZE, EXTENT * max(dimensions))
