from . import mathx

SMOOTH_PASSES = 2
SIMPLIFY = 0.02
MAX_POINTS = 400


def smooth(points, passes=SMOOTH_PASSES):
    out = list(points)
    for _ in range(passes):
        if len(out) < 3:
            break
        out = [out[0]] + [
            mathx.mul(mathx.add(mathx.add(out[i - 1], out[i + 1]), mathx.mul(out[i], 2.0)), 0.25)
            for i in range(1, len(out) - 1)] + [out[-1]]
    return out


def deviation(point, start, end):
    edge = mathx.sub(end, start)
    size = mathx.dot(edge, edge)
    if size == 0.0:
        return mathx.distance(point, start)
    along = min(1.0, max(0.0, mathx.dot(mathx.sub(point, start), edge) / size))
    return mathx.distance(point, mathx.add(start, mathx.mul(edge, along)))


def simplify(points, tolerance):
    if len(points) < 3:
        return list(points)
    keep = {0, len(points) - 1}
    pending = [(0, len(points) - 1)]
    while pending:
        first, last = pending.pop()
        worst, index = 0.0, None
        for i in range(first + 1, last):
            gap = deviation(points[i], points[first], points[last])
            if gap > worst:
                worst, index = gap, i
        if index is not None and worst > tolerance:
            keep.add(index)
            pending += [(first, index), (index, last)]
    return [points[i] for i in sorted(keep)]


def thin(points):
    return points[::2] if len(points) > MAX_POINTS else points


def perpendicular(direction, hint):
    flat = mathx.sub(hint, mathx.mul(direction, mathx.dot(hint, direction)))
    if mathx.length(flat) < 1e-6:
        flat = mathx.cross(direction, (1.0, 0.0, 0.0) if abs(direction[0]) < 0.9
                           else (0.0, 1.0, 0.0))
    return mathx.normalize(flat)


def tangents(points):
    last = len(points) - 1
    out = []
    for i in range(len(points)):
        out.append(mathx.normalize(mathx.sub(points[min(i + 1, last)], points[max(i - 1, 0)])))
    return out


def frames(points, right, up):
    if len(points) == 1:
        return [(right, up, mathx.cross(right, up))]
    out = []
    v = up
    for t in tangents(points):
        v = perpendicular(t, v)
        out.append((mathx.cross(v, t), v, t))
    return out
