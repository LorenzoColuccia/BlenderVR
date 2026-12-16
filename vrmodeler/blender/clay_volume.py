import time
from itertools import count, product

import numpy as np

from ..core.toolstate import SHAPE_KINDS
from . import clay_nets, clay_shade, clay_stamps

TILE = 8
PAD = TILE + 2
DIVISIONS = 8.0
BUDGET = 0.004
BATCH = 16
SKIP = 0.05
BIAS = 1 << 20
NEAR = 1.75
MAX_TRIS = 60_000
SERIAL = count(1)


def spans(lo, hi):
    out = []
    for k in range(-((TILE - lo) // TILE), (hi + 1) // TILE + 1):
        origin = k * TILE - 1
        a0, a1 = max(lo, origin), min(hi, origin + PAD - 1)
        if a0 <= a1:
            out.append((k, slice(a0 - origin, a1 - origin + 1), slice(a0 - lo, a1 - lo + 1)))
    return out


def cell_keys(cells):
    packed = (cells.astype(np.int64) + BIAS)
    return (packed[..., 0] << 42) | (packed[..., 1] << 21) | packed[..., 2]


class ClayVolume:
    drawn = True
    solid = None

    def __init__(self, kind, radius, right, up):
        self.round = kind == SHAPE_KINDS[0]
        self.voxel = radius / DIVISIONS
        self.half = DIVISIONS
        self.frame = clay_stamps.frame_of(right, up)
        self.tiles, self.dirty, self.meshes = {}, set(), {}
        self.count = 0
        self.last = None
        self.version = 0
        self.serial = next(SERIAL)
        self.cached = (-1, None, None, None)
        self.fresh = None

    def empty(self):
        return not self.tiles

    def full(self):
        return self.count > MAX_TRIS

    def put(self, key, found=None):
        old = self.meshes.pop(key, None)
        self.count -= 0 if old is None else len(old[0])
        if found is not None:
            self.meshes[key] = found
            self.count += len(found[0])

    def release(self):
        return None

    def grow(self, point, right=None, up=None):
        here = np.asarray(point, np.float32) / self.voxel
        before = self.last if self.last is not None else here
        frame = self.frame if right is None or self.round else clay_stamps.frame_of(right, up)
        if self.last is not None and float(np.linalg.norm(here - before)) < SKIP and (
                self.round or clay_stamps.turn(self.frame, frame) * self.half * clay_stamps.REACH < SKIP):
            return False
        if self.round:
            low, field = clay_stamps.swept_ball(before, here, self.half)
        else:
            low, field = clay_stamps.swept_cube(before, here, self.frame, frame, self.half)
        self.last, self.frame = here, frame
        self.write(low, field)
        return True

    def blank(self, key):
        return np.full((PAD, PAD, PAD), clay_stamps.BAND, dtype=np.float32)

    def merge(self, old, new):
        fresh = new < old
        if not fresh.any():
            return False
        near = bool((fresh & (new < NEAR) & (old > -clay_stamps.BAND)).any())
        np.minimum(old, new, out=old)
        return near

    def write(self, low, field):
        high = low + np.array(field.shape) - 1
        self.fresh = (low, high)
        axes = [spans(int(low[i]), int(high[i])) for i in range(3)]
        for (kx, tx, vx), (ky, ty, vy), (kz, tz, vz) in product(*axes):
            new = field[vx, vy, vz]
            if new.min() >= clay_stamps.BAND:
                continue
            key = (kx, ky, kz)
            tile = self.tiles.get(key)
            if tile is None:
                tile = self.tiles[key] = self.blank(key)
            if self.merge(tile[tx, ty, tz], new):
                self.dirty.add(key)

    def pump(self, near=None, budget=None):
        budget = BUDGET if budget is None else budget
        began = time.perf_counter()
        order = list(self.dirty)
        if near is not None and order:
            here = np.floor(np.asarray(near, np.float32) / self.voxel / TILE)
            order.sort(key=lambda key: float(np.sum((np.asarray(key) - here) ** 2)))
        while order:
            self.refresh(order[:BATCH])
            order = order[BATCH:]
            if time.perf_counter() - began >= budget:
                break
        return len(order)

    def settle(self):
        self.pump(None, float("inf"))

    def refresh(self, keys):
        self.dirty.difference_update(keys)
        keys = [key for key in keys if key in self.tiles]
        grids = np.stack([self.tiles[key] for key in keys])
        hit = [i for i in range(len(keys)) if grids[i].min() < 0.0 <= grids[i].max()]
        for i, key in enumerate(keys):
            if i not in hit:
                self.put(key)
        if hit:
            self.store([keys[i] for i in hit], grids[hit])
        self.version += 1

    def store(self, keys, grids):
        found, quad, owner = clay_nets.mesh(grids)
        origin = np.array(keys, dtype=np.int64) * TILE - 1
        tile = found["tile"]
        world = (found["position"] + origin[tile].astype(np.float32)) * self.voxel
        ids = cell_keys(found["cell"] + origin[tile])
        tri = clay_nets.triangles(quad)
        who = np.concatenate([owner, owner])
        order = np.argsort(who, kind="stable")
        tri, who = tri[order], who[order]
        bounds = np.searchsorted(who, np.arange(len(keys) + 1))
        for i, key in enumerate(keys):
            part = tri[bounds[i]:bounds[i + 1]]
            if len(part):
                normal = found["normal"][part]
                self.put(key, (world[part], normal, ids[part], clay_shade.colors(normal.reshape(-1, 3))))
            else:
                self.put(key)

    def gather(self):
        if self.cached[0] != self.version:
            parts = list(self.meshes.values())
            if parts:
                position = np.concatenate([p[0] for p in parts]).reshape(-1, 3)
                normal = np.concatenate([p[1] for p in parts]).reshape(-1, 3)
                color = np.concatenate([p[3] for p in parts])
            else:
                position = normal = np.zeros((0, 3), dtype=np.float32)
                color = np.zeros((0, 4), dtype=np.float32)
            self.cached = (self.version, position, normal, color)
        return self.cached

    def surface(self):
        return self.gather()[1:3]

    def shaded(self):
        found = self.gather()
        return found[1], found[3]

    def shape(self):
        parts = list(self.meshes.values())
        if not parts:
            return {"vertices": [], "faces": [], "smooth": True}
        ids = np.concatenate([p[2] for p in parts]).reshape(-1)
        position = np.concatenate([p[0] for p in parts]).reshape(-1, 3)
        _, first, inverse = np.unique(ids, return_index=True, return_inverse=True)
        return {"vertices": position[first].astype(np.float64),
                "faces": inverse.reshape(-1, 3).astype(np.int64), "smooth": True}
