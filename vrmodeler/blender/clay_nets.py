import numpy as np

CORNERS = tuple((i, j, k) for k in (0, 1) for j in (0, 1) for i in (0, 1))
EDGES = ((0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7))
EDGE_A = np.array([a for a, _ in EDGES])
EDGE_B = np.array([b for _, b in EDGES])
CORNER_XYZ = np.array(CORNERS, dtype=np.float32)
EDGE_SPAN = CORNER_XYZ[EDGE_B] - CORNER_XYZ[EDGE_A]
WIDTH = np.array([[1, 3, 5, 7], [2, 3, 6, 7], [4, 5, 6, 7]])
LOW = np.array([[0, 2, 4, 6], [0, 1, 4, 5], [0, 1, 2, 3]])


def corner_views(grid):
    size = grid.shape[1] - 1
    return [grid[:, i:i + size, j:j + size, k:k + size] for i, j, k in CORNERS]


def vertices(grid):
    views = corner_views(grid)
    count = np.zeros(views[0].shape, dtype=np.uint8)
    for view in views:
        count += view < 0
    picked = np.nonzero((count > 0) & (count < 8))
    values = np.stack([view[picked] for view in views])
    low, high = values[EDGE_A], values[EDGE_B]
    crossing = (low < 0) != (high < 0)
    gap = np.where(crossing, low - high, 1.0)
    along = np.where(crossing, low / gap, 0.0)
    spots = EDGE_SPAN[:, None, :] * along[:, :, None] + CORNER_XYZ[EDGE_A][:, None, :]
    weight = crossing.astype(np.float32)
    position = (spots * weight[:, :, None]).sum(axis=0) / np.maximum(weight.sum(axis=0), 1.0)[:, None]
    slope = np.stack([values[WIDTH[a]].sum(axis=0) - values[LOW[a]].sum(axis=0) for a in range(3)], axis=1)
    length = np.maximum(np.linalg.norm(slope, axis=1), 1e-12)
    ids = np.full(count.shape, -1, dtype=np.int32)
    ids[picked] = np.arange(len(picked[0]), dtype=np.int32)
    cells = np.stack(picked[1:], axis=1)
    return {"tile": picked[0].astype(np.int32), "cell": cells.astype(np.int32),
            "position": position.astype(np.float32) + cells.astype(np.float32),
            "normal": (slope / length[:, None]).astype(np.float32), "ids": ids}


def quads(grid, ids):
    inside = grid < 0
    size = grid.shape[1] - 2
    out, owner = [], []
    for axis in range(3):
        moved = np.moveaxis(inside, axis + 1, 1)
        change = moved[:, :-1] != moved[:, 1:]
        tile, i, j, k = np.nonzero(change[:, 1:size + 1, 1:size + 1, 1:size + 1])
        i, j, k = i + 1, j + 1, k + 1
        flip = ~moved[:, :-1][tile, i, j, k]
        if axis == 1:
            flip = ~flip
        look = np.moveaxis(ids, axis + 1, 1)
        quad = np.stack([look[tile, i, j - 1, k - 1], look[tile, i, j, k - 1],
                         look[tile, i, j, k], look[tile, i, j - 1, k]], axis=1)
        quad[flip] = quad[flip][:, ::-1]
        out.append(quad)
        owner.append(tile)
    return np.concatenate(out), np.concatenate(owner)


def mesh(grid):
    found = vertices(grid)
    quad, owner = quads(grid, found.pop("ids"))
    return found, quad, owner


def triangles(quad):
    return np.concatenate([quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]])
