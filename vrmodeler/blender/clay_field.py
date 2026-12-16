from itertools import product

import numpy as np
from mathutils.bvhtree import BVHTree

from . import clay_stamps
from .clay_volume import BIAS, PAD, TILE, cell_keys

HALF = 0.5
MAX_SAMPLES = 6_000_000
MAX_POINTS = 300_000
MAX_TILES = 4_000
MAX_SPAN = 200_000
CHUNK = 2_000_000
MASK = (1 << 21) - 1
REACH = (-1, 0, 1, 2)
OFFSETS = np.array(list(product(REACH, repeat=3)), dtype=np.int64)
PUSH = (OFFSETS[:, 0] << 42) + (OFFSETS[:, 1] << 21) + OFFSETS[:, 2]
AROUND = np.array(list(product((-1, 0, 1), repeat=3)), dtype=np.int64)


class Refused(Exception):
    pass


def unpack(keys):
    return np.stack([(keys >> 42) - BIAS, ((keys >> 21) & MASK) - BIAS, (keys & MASK) - BIAS], axis=1)


def lattice(count):
    i, j = np.meshgrid(np.arange(count + 1), np.arange(count + 1), indexing="ij")
    keep = i + j <= count
    a, b = i[keep] / count, j[keep] / count
    return np.stack([a, b, 1.0 - a - b], axis=1).astype(np.float32)


def touched(world, tris, voxel):
    corner = world[tris] / voxel
    longest = np.linalg.norm(corner - np.roll(corner, 1, axis=1), axis=2).max(axis=1)
    splits = np.maximum(1, np.ceil(longest / HALF)).astype(np.int64)
    if int(np.sum((splits + 1) * (splits + 2) // 2)) > MAX_SAMPLES:
        raise Refused("The mesh is too coarse for this cell size")
    found = []
    for count in np.unique(splits):
        group, weights = corner[splits == count], lattice(int(count))
        step = max(1, CHUNK // len(weights))
        for start in range(0, len(group), step):
            points = np.einsum("pk,tkc->tpc", weights, group[start:start + step]).reshape(-1, 3)
            found.append(np.unique(cell_keys(np.floor(points).astype(np.int64))))
    return np.unique(np.concatenate(found))


def grown(keys):
    if len(keys) * 3 > MAX_POINTS:
        raise Refused("The object is too big for this cell size")
    points = np.unique((keys[:, None] + PUSH[None, :]).ravel())
    if len(points) > MAX_POINTS:
        raise Refused("The object is too big for this cell size")
    return unpack(points)


def signed(tree, points):
    where, normal, away = [], [], []
    for spot in points.tolist():
        found = tree.find_nearest(spot)
        where.append(found[0])
        normal.append(found[1])
        away.append(found[3])
    outward = ((points - np.array(where)) * np.array(normal)).sum(axis=1) >= 0.0
    return np.where(outward, 1.0, -1.0) * np.array(away)


def owners(points):
    rows, keys, local = [], [], []
    base = points // TILE
    for shift in AROUND:
        owner = base + shift
        here = points - (owner * TILE - 1)
        good = np.all((here >= 0) & (here < PAD), axis=1)
        rows.append(np.nonzero(good)[0])
        keys.append(owner[good])
        local.append(here[good])
    return np.concatenate(rows), np.concatenate(keys), np.concatenate(local)


def sweep(sign, axis):
    known = sign != 0.0
    size = sign.shape[axis]
    at = np.arange(size).reshape([-1 if i == axis else 1 for i in range(4)])
    before = np.maximum.accumulate(np.where(known, at, -1), axis=axis)
    after = np.flip(np.minimum.accumulate(np.flip(np.where(known, at, size), axis), axis=axis), axis)
    back = np.where(before >= 0, at - before, size + 1)
    front = np.where(after < size, after - at, size + 1)
    pick = np.clip(np.where(back <= front, before, after), 0, size - 1)
    copied = np.where(np.minimum(back, front) <= size, np.take_along_axis(sign, pick, axis=axis), 0.0)
    return np.where(known, sign, copied).astype(np.float32)


def spread(grid):
    empty = np.isnan(grid)
    sign = np.where(empty, 0.0, np.where(grid < 0.0, -1.0, 1.0)).astype(np.float32)
    for axis in (1, 2, 3):
        sign = sweep(sign, axis)
    grid[empty] = (np.where(sign == 0.0, 1.0, sign) * clay_stamps.BAND)[empty]
    return grid


def assemble(points, values):
    rows, keys, local = owners(points)
    names, first, inverse = np.unique(cell_keys(keys), return_index=True, return_inverse=True)
    if len(names) > MAX_TILES:
        raise Refused("The object is too big for this cell size")
    grid = np.full((len(names), PAD, PAD, PAD), np.nan, dtype=np.float32)
    grid[inverse.reshape(-1), local[:, 0], local[:, 1], local[:, 2]] = values[rows]
    return keys[first], np.clip(spread(grid), -clay_stamps.BAND, clay_stamps.BAND)


def interior(tree, walls, voxel):
    low, high = walls.min(axis=0) - 1, walls.max(axis=0) + 1
    if int(np.prod(high - low + 1)) > MAX_SPAN:
        raise Refused("The object is too big for this cell size")
    axes = [np.arange(low[i], high[i] + 1) for i in range(3)]
    every = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    free = every[~np.isin(cell_keys(every), cell_keys(walls))]
    if not len(free):
        return set()
    centers = (free * TILE + (TILE - 1) / 2.0) * voxel
    return {tuple(key) for key in free[signed(tree, centers) < 0.0].tolist()}


def convert(world, tris, voxel):
    tree = BVHTree.FromPolygons(world.tolist(), tris.tolist(), all_triangles=True)
    points = grown(touched(world, tris, voxel))
    values = signed(tree, points * voxel) / voxel
    walls, grid = assemble(points, values)
    tiles = {tuple(key): grid[i] for i, key in enumerate(walls.tolist())}
    return tiles, interior(tree, walls, voxel)
