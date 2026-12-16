import numpy as np

from . import clay_field
from .clay_volume import TILE, cell_keys

EPS = 0.01
LIMIT = 24
CLOSER = 3
FIRST = np.array([(0, 0), (0, 1), (1, 0), (1, 1)])
NONE = (np.zeros((0, 3), dtype=np.int64), np.zeros(0, dtype=np.float32))


def checkers(grid, erode=False):
    found = []
    for axis in range(3):
        u, v = [i for i in range(3) if i != axis]
        g = np.moveaxis(grid, [u + 1, v + 1, axis + 1], [1, 2, 3])
        corners = [g[:, :-1, :-1], g[:, :-1, 1:], g[:, 1:, :-1], g[:, 1:, 1:]]
        inside = [c < 0.0 for c in corners]
        bad = (inside[0] == inside[3]) & (inside[1] == inside[2]) & (inside[0] != inside[1])
        t, i, j, k = np.nonzero(bad)
        if not len(t):
            continue
        close = np.stack([c[t, i, j, k] for c in corners])
        reach = np.abs(close) + (np.where(close < 0.0, 0.0, np.inf) if erode else 0.0)
        pick = np.argmin(reach, axis=0)
        spot = np.zeros((len(t), 3), dtype=np.int64)
        spot[:, u], spot[:, v], spot[:, axis] = i + FIRST[pick, 0], j + FIRST[pick, 1], k
        found.append((t, spot, close[pick, np.arange(len(t))]))
    return found


def flips(tiles, keys, erode=False):
    keys = sorted(key for key in keys if key in tiles)
    if not keys:
        return NONE
    origin = np.array(keys, dtype=np.int64) * TILE - 1
    spots, old = [], []
    for tile, spot, value in checkers(np.stack([tiles[key] for key in keys]), erode):
        spots.append(origin[tile] + spot)
        old.append(value)
    if not spots:
        return NONE
    spots, old = np.concatenate(spots), np.concatenate(old)
    _, first = np.unique(cell_keys(spots), return_index=True)
    return spots[first], np.where(old[first] < 0.0, EPS, -EPS).astype(np.float32)


def place(solid, spots, values):
    rows, keys, local = clay_field.owners(spots)
    touched = set()
    for row, key, here in zip(rows.tolist(), keys.tolist(), local.tolist()):
        key = tuple(key)
        tile = solid.tiles.get(key)
        if tile is None:
            tile = solid.tiles[key] = solid.blank(key)
        tile[tuple(here)] = values[row]
        touched.add(key)
    return touched


def repair(solid, keys=None):
    keys = set(solid.tiles if keys is None else keys)
    for turn in range(LIMIT):
        spots, values = flips(solid.tiles, keys, turn >= CLOSER)
        if not len(spots):
            return 0
        keys = place(solid, spots, values)
        solid.dirty |= keys
    return len(flips(solid.tiles, keys, True)[0])
