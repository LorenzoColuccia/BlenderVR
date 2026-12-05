from itertools import pairwise

from . import knife, knife_plane, mathx, sheet

COLORS = {"ready": (0.7, 0.95, 1.0, 0.9), "active": (1.0, 1.0, 1.0, 1.0)}
BEAM_RGB = (0.55, 0.9, 1.0)
ALPHA = {"ready": 0.0, "active": 0.4}
HALF = 0.5
ACROSS = 6
TIP = 0.012
RIBBON_POINTS = 40


def beam(points, hint, scale):
    path = knife.prepare(points, scale)
    if len(path) < 2 or knife.length_of(path) < 1e-9:
        return None
    center, normal, axes = knife.plane_of(path, hint, scale)
    closed = knife.is_closed(knife_plane.flatten(path, center, axes))
    return {"path": path, "normal": normal, "closed": closed}


def sample(path, closed):
    step = max(1, -(-len(path) // RIBBON_POINTS))
    out = path[::step] + ([path[-1]] if (len(path) - 1) % step else [])
    return out + [path[0]] if closed else out


def marker(item):
    forward = mathx.cross(item["right"], item["up"])
    size = TIP * item["scale"]
    coords = []
    for axis in (item["right"], item["up"], forward):
        offset = mathx.mul(axis, size)
        coords += [mathx.sub(item["tip"], offset), mathx.add(item["tip"], offset)]
    return coords


def lines(item):
    coords = marker(item)
    path = item.get("path") or ()
    for a, b in pairwise(path):
        coords += [a, b]
    if item.get("closed") and len(path) > 2:
        coords += [path[-1], path[0]]
    return coords


def beam_triangles(item):
    path = item.get("path") or ()
    if len(path) < 2:
        return []
    return sheet.ribbon(sample(path, item["closed"]), item["normal"], HALF * item["scale"],
                        across=ACROSS)
