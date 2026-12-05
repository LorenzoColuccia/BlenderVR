from . import mathx, xform_math


def bounds_center(corners):
    low = tuple(min(c[i] for c in corners) for i in range(3))
    high = tuple(max(c[i] for c in corners) for i in range(3))
    return tuple((a + b) / 2.0 for a, b in zip(low, high))


def to_world(poses):
    pivot = xform_math.center([pose[0] for _, pose in poses])
    return [(name, mathx.sub(pose[0], pivot), pose[1]) for name, pose in poses]

