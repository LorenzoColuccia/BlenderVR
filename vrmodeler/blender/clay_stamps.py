import math

import numpy as np

BAND = 3.0
DEEP = 9.0
STEP = 1.0
MAX_STAMPS = 64
TINY = 1e-6
REACH = math.sqrt(3.0)


def space(lo, hi):
    axes = [np.arange(lo[i], hi[i] + 1, dtype=np.float32) for i in range(3)]
    return axes[0][:, None, None], axes[1][None, :, None], axes[2][None, None, :]


def capsule(lo, hi, a, b, radius):
    x, y, z = space(lo, hi)
    px, py, pz = x - a[0], y - a[1], z - a[2]
    edge = b - a
    size = float(edge @ edge)
    if size > 1e-9:
        t = np.clip((px * edge[0] + py * edge[1] + pz * edge[2]) / size, 0.0, 1.0)
        px, py, pz = px - t * edge[0], py - t * edge[1], pz - t * edge[2]
    return np.clip(np.sqrt(px * px + py * py + pz * pz) - radius, -DEEP, BAND)


def cube(lo, hi, center, frame, half):
    x, y, z = space(lo, hi)
    px, py, pz = x - center[0], y - center[1], z - center[2]
    gaps = [np.abs(px * axis[0] + py * axis[1] + pz * axis[2]) - half for axis in frame]
    outside = np.zeros(gaps[0].shape, dtype=np.float32)
    for gap in gaps:
        outside += np.maximum(gap, 0.0) ** 2
    inside = np.minimum(np.maximum(np.maximum(gaps[0], gaps[1]), gaps[2]), 0.0)
    return np.clip(np.sqrt(outside) + inside, -DEEP, BAND)


def bounds(points, reach):
    low = np.floor(np.min(points, axis=0) - reach).astype(int)
    high = np.ceil(np.max(points, axis=0) + reach).astype(int)
    return low, high


def frame_of(right, up):
    right = np.asarray(right, dtype=np.float32)
    right = right / max(float(np.linalg.norm(right)), TINY)
    up = np.asarray(up, dtype=np.float32)
    up = up - right * float(right @ up)
    up = up / max(float(np.linalg.norm(up)), TINY)
    return [right, up, np.cross(right, up).astype(np.float32)]


def blend(a, b, t):
    right = a[0] + (b[0] - a[0]) * t
    up = a[1] + (b[1] - a[1]) * t
    if float(np.linalg.norm(right)) < TINY or float(np.linalg.norm(up)) < TINY:
        return b
    return frame_of(right, up)


def turn(a, b):
    cosine = (sum(float(x @ y) for x, y in zip(a, b)) - 1.0) / 2.0
    return math.acos(min(1.0, max(-1.0, cosine)))


def stamps(a, b, first, last, half):
    need = max(float(np.linalg.norm(b - a)) / STEP, turn(first, last) * half * REACH / STEP)
    count = min(MAX_STAMPS, max(1, math.ceil(need)))
    return [(a + (b - a) * (i / count), blend(first, last, i / count)) for i in range(1, count + 1)]


def swept_cube(a, b, first, last, half):
    reach = half * REACH + BAND
    low, high = bounds(np.stack([a, b]), reach)
    field = np.full(tuple(high - low + 1), BAND, dtype=np.float32)
    for center, frame in stamps(a, b, first, last, half):
        lo, hi = bounds(center[None, :], reach)
        part = field[tuple(slice(lo[i] - low[i], hi[i] - low[i] + 1) for i in range(3))]
        np.minimum(part, cube(lo, hi, center, frame, half), out=part)
    return low, field


def swept_ball(a, b, radius):
    low, high = bounds(np.stack([a, b]), radius + BAND)
    return low, capsule(low, high, a, b, radius)
