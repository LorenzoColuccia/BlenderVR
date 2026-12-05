import math

from . import mathx
from .shape_lines import disc

COLORS = {"ready": (0.55, 0.9, 1.0, 0.95), "miss": (0.6, 0.62, 0.7, 0.6),
          "active": (0.4, 1.0, 0.55, 1.0)}
BALL_RGB = {"ready": (0.55, 0.9, 1.0), "miss": (0.7, 0.72, 0.8), "active": (0.4, 1.0, 0.55)}
ALPHA = {"ready": 0.16, "miss": 0.07, "active": 0.28}
SOFT_ALPHA = 0.06
LONGITUDES = 16
LATITUDES = 10
AXES = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
MARKER = 0.12


def lines(item):
    center, radius = item["center"], item["radius"]
    axes = item.get("axes", AXES)
    x, y, z = axes
    coords = disc(center, x, y, radius) + disc(center, y, z, radius) + disc(center, z, x, radius)
    size = radius * MARKER
    for axis in axes:
        offset = mathx.mul(axis, size)
        coords += [mathx.sub(center, offset), mathx.add(center, offset)]
    return coords


def point(center, radius, latitude, longitude):
    ring = radius * math.cos(latitude)
    return (center[0] + ring * math.cos(longitude), center[1] + radius * math.sin(latitude),
            center[2] + ring * math.sin(longitude))


def triangles(item):
    center, radius = item["center"], item["radius"]
    grid = [[point(center, radius, math.pi * (j / LATITUDES - 0.5), 2.0 * math.pi * i / LONGITUDES)
             for i in range(LONGITUDES + 1)] for j in range(LATITUDES + 1)]
    out = []
    for j in range(LATITUDES):
        for i in range(LONGITUDES):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            out += [(a, 1.0), (b, 1.0), (c, 1.0), (a, 1.0), (c, 1.0), (d, 1.0)]
    return out
