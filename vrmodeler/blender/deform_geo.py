import numpy as np

FALLOFFS = ("smooth", "linear", "sharp", "round", "flat")


def inside(points, center, radius):
    near = np.nonzero(np.all(np.abs(points - center) <= radius, axis=1))[0]
    distance = np.linalg.norm(points[near] - center, axis=1)
    keep = distance < radius
    return near[keep], distance[keep]


def falloff(distance, radius, kind="smooth"):
    ratio = np.clip(distance / radius, 0.0, 1.0)
    free = 1.0 - ratio
    if kind == "linear":
        return free
    if kind == "sharp":
        return free * free
    if kind == "round":
        return np.sqrt(1.0 - ratio * ratio)
    if kind == "flat":
        return np.ones_like(ratio)
    return free * free * (3.0 - 2.0 * free)


def rotation_vector(quaternion):
    w, x, y, z = quaternion
    if w < 0.0:
        w, x, y, z = -w, -x, -y, -z
    axis = np.array((x, y, z), dtype=np.float32)
    sine = float(np.linalg.norm(axis))
    if sine < 1e-9:
        return np.zeros(3, dtype=np.float32)
    return axis / sine * (2.0 * np.arctan2(sine, w))


def turned(rel, angles, vector):
    size = float(np.linalg.norm(vector))
    if size < 1e-9:
        return rel
    axis = vector / size
    cos, sin = np.cos(angles)[:, None], np.sin(angles)[:, None]
    along = (rel @ axis)[:, None] * axis
    return rel * cos + np.cross(axis, rel) * sin + along * (1.0 - cos)
