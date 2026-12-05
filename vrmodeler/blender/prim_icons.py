import math

import numpy as np

from . import primitive_mesh

YAW = math.radians(-35.0)
PITCH = math.radians(58.0)
LIGHT = (-0.45, -0.55, 0.7)
BASE = np.array((0.80, 0.83, 0.88), dtype=np.float64)
DARKEST = 0.38
FILL = 0.9
CACHE = {}


def view_matrix():
    cy, sy, cp, sp = math.cos(YAW), math.sin(YAW), math.cos(PITCH), math.sin(PITCH)
    yaw = np.array([[cy, -sy, 0.0], [sy, cy, 0.0], [0.0, 0.0, 1.0]])
    pitch = np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]])
    return pitch @ yaw


def normals_of(corners):
    cross = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    length = np.linalg.norm(cross, axis=1, keepdims=True)
    return cross / np.maximum(length, 1e-12)


def build(kind):
    found = primitive_mesh.mesh(kind)
    if found is None:
        return None
    points, triangles = found
    seen = points.astype(np.float64) @ view_matrix().T
    corners = seen[triangles]
    normals = normals_of(corners)
    facing = normals[:, 1] < 0.0
    keep = np.ones(len(normals), dtype=bool) if not primitive_mesh.closed(kind) else facing
    corners, normals = corners[keep], normals[keep]
    light = np.array(LIGHT) / np.linalg.norm(LIGHT)
    shade = DARKEST + (1.0 - DARKEST) * np.abs(normals @ light)
    order = np.argsort(-corners[:, :, 1].mean(axis=1))
    corners, shade = corners[order], shade[order]
    flat = corners[:, :, [0, 2]].reshape(-1, 2)
    low, high = flat.min(axis=0), flat.max(axis=0)
    span = max(float((high - low).max()), 1e-9)
    unit = (flat - (low + high) / 2.0) / span * FILL + 0.5
    colors = np.repeat(shade, 3)[:, None] * BASE[None, :]
    alpha = np.ones((len(colors), 1))
    return ([tuple(p) for p in unit.tolist()],
            [tuple(c) for c in np.hstack([colors, alpha]).tolist()])


def triangles(kind):
    if kind not in CACHE:
        CACHE[kind] = build(kind)
    return CACHE[kind]
