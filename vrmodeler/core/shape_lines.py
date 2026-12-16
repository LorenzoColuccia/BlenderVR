import math

from . import mathx

SEGMENTS = 24
CORNERS = ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1),
           (1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1))
EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
         (0, 4), (1, 5), (2, 6), (3, 7))


def loop(points):
    coords = []
    for i, point in enumerate(points):
        coords += [point, points[(i + 1) % len(points)]]
    return coords


def disc(center, first, second, radius, count=SEGMENTS):
    return loop([mathx.add(center, mathx.add(mathx.mul(first, radius * math.cos(2.0 * math.pi * i / count)),
                                             mathx.mul(second, radius * math.sin(2.0 * math.pi * i / count))))
                 for i in range(count)])
