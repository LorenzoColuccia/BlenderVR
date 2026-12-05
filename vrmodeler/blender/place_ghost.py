import numpy as np

from . import primitive_mesh

RGB = {"add": (0.25, 0.85, 0.4), "subtract": (1.0, 0.22, 0.2)}
ALPHA = {"ready": 0.32, "placed": 0.7}
LIGHT = (0.3, 0.4, 0.85)
DARKEST = 0.6


def world_points(item):
    points, triangles = primitive_mesh.mesh(item["kind"])
    basis = np.array(item["axes"], dtype=np.float64)
    moved = points.astype(np.float64) @ basis * item["size"] + np.array(item["center"])
    return moved[triangles]


def shades(corners):
    cross = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    length = np.maximum(np.linalg.norm(cross, axis=1), 1e-12)
    light = np.array(LIGHT) / np.linalg.norm(LIGHT)
    return DARKEST + (1.0 - DARKEST) * np.abs((cross / length[:, None]) @ light)


def batch(item):
    if primitive_mesh.mesh(item["kind"]) is None:
        return [], []
    corners = world_points(item)
    rgb = np.array(RGB[item["sign"]])
    tint = np.repeat(shades(corners), 3)[:, None] * rgb[None, :]
    alpha = np.full((len(tint), 1), ALPHA[item["state"]])
    return (corners.reshape(-1, 3).tolist(), np.hstack([tint, alpha]).tolist())
