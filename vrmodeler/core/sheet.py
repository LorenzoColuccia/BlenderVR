import itertools

from . import mathx

ACROSS = 8
START = 0.3


def smooth(value):
    value = min(1.0, max(0.0, value))
    return value * value * (3.0 - 2.0 * value)


def fade(distance, start=START):
    return 1.0 - smooth((distance - start) / (1.0 - start))


def ribbon(points, axis, half, weights=None, across=ACROSS):
    rows = []
    for index, point in enumerate(points):
        weight = 1.0 if weights is None else weights[index]
        row = []
        for step in range(-across, across + 1):
            t = step / across
            row.append((mathx.add(point, mathx.mul(axis, half * t)), weight * fade(abs(t))))
        rows.append(row)
    triangles = []
    for near, far in itertools.pairwise(rows):
        for i in range(len(near) - 1):
            triangles += [near[i], far[i], far[i + 1], near[i], far[i + 1], near[i + 1]]
    return triangles
