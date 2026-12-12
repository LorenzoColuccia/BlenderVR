import numpy as np

from . import clay_stamps
from .clay_volume import PAD, TILE, cell_keys

BLANK = np.full((PAD, PAD, PAD), clay_stamps.BAND, dtype=np.float32)
CORNERS = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]


def mix(a, b, t):
    return a + (b - a) * t


def sample(tiles, voxel, points):
    scaled = np.asarray(points, dtype=np.float32) / voxel
    cell = np.floor(scaled).astype(np.int64)
    x, y, z = (scaled - cell).astype(np.float32).T
    owner = cell // TILE
    _, first, inverse = np.unique(cell_keys(owner), return_index=True, return_inverse=True)
    grids = np.stack([tiles.get(tuple(int(v) for v in owner[i]), BLANK) for i in first])
    ix, iy, iz = (cell - owner * TILE + 1).T
    v = {c: grids[inverse.reshape(-1), ix + c[0], iy + c[1], iz + c[2]] for c in CORNERS}
    plane = [[mix(v[0, j, k], v[1, j, k], x) for k in (0, 1)] for j in (0, 1)]
    depth = mix(mix(plane[0][0], plane[1][0], y), mix(plane[0][1], plane[1][1], y), z)
    gx = mix(mix(v[1, 0, 0] - v[0, 0, 0], v[1, 1, 0] - v[0, 1, 0], y),
             mix(v[1, 0, 1] - v[0, 0, 1], v[1, 1, 1] - v[0, 1, 1], y), z)
    gy = mix(mix(v[0, 1, 0] - v[0, 0, 0], v[1, 1, 0] - v[1, 0, 0], x),
             mix(v[0, 1, 1] - v[0, 0, 1], v[1, 1, 1] - v[1, 0, 1], x), z)
    gz = mix(mix(v[0, 0, 1] - v[0, 0, 0], v[1, 0, 1] - v[1, 0, 0], x),
             mix(v[0, 1, 1] - v[0, 1, 0], v[1, 1, 1] - v[1, 1, 0], x), y)
    return depth, np.stack([gx, gy, gz], axis=1)
