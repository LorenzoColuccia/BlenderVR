import itertools

from . import mathx, ring_spec

MIN_GAP = 0.001
MAX_RINGS = 8


def subsets(on):
    axes = [axis for axis in range(3) if on[axis]]
    return [found for size in range(1, len(axes) + 1)
            for found in itertools.combinations(axes, size)]


def reflect(point, frame, flipped):
    offset = mathx.sub(point, frame["origin"])
    for axis in flipped:
        direction = frame["axes"][axis]
        offset = mathx.sub(offset, mathx.mul(direction, 2.0 * mathx.dot(offset, direction)))
    return mathx.add(frame["origin"], offset)


def rings(found, frame):
    out = []
    for ring in found:
        for flipped in subsets(frame["on"]):
            center = reflect(ring["center"], frame, flipped)
            if mathx.length(mathx.sub(center, ring["center"])) >= MIN_GAP:
                out.append(dict(ring, center=center, mirrored=True,
                                color=ring_spec.mirrored(ring["color"])))
    return out
