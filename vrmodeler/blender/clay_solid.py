import numpy as np

from ..core.toolstate import SHAPE_KINDS
from . import clay_repair, clay_stamps
from .clay_volume import DIVISIONS, NEAR, PAD, ClayVolume


class Solid(ClayVolume):
    drawn = False

    def __init__(self, tiles, inside, voxel):
        super().__init__(SHAPE_KINDS[0], voxel * DIVISIONS, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        self.tiles, self.inside = tiles, inside
        self.dirty = set(tiles)
        self.add = True
        self.changed = False
        self.leftover = clay_repair.repair(self)
        self.settle()

    def begin(self, kind, radius, right, up, sign):
        self.round = kind == SHAPE_KINDS[0]
        self.half = radius / self.voxel
        self.frame = clay_stamps.frame_of(right, up)
        self.last = None
        self.add = sign == "add"

    def blank(self, key):
        return np.full((PAD, PAD, PAD), -clay_stamps.BAND if key in self.inside else clay_stamps.BAND,
                       dtype=np.float32)

    def merge(self, old, new):
        if self.add:
            after = np.minimum(old, new)
        else:
            after = np.minimum(np.maximum(old, -new), clay_stamps.BAND)
        moved = after != old
        if not moved.any():
            return False
        near = bool((moved & (np.minimum(np.abs(old), np.abs(after)) < NEAR)).any())
        old[...] = after
        self.changed = self.changed or near
        return near
