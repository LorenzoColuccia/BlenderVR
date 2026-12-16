import bpy
import numpy as np

from . import clay_sample
from .clay_volume import ClayVolume

PASSES = 2
SPACE = 4
TINY = 1e-6
POSITION = "position"


def read(mesh):
    found = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.attributes[POSITION].data.foreach_get("vector", found)
    return found.reshape(-1, 3)


class CarvedVolume(ClayVolume):
    drawn = False

    def __init__(self, kind, radius, right, up, obj):
        super().__init__(kind, radius, right, up)
        self.name = obj.name
        self.rest = read(obj.data)
        matrix = np.array(obj.matrix_world, dtype=np.float64)
        inverse = np.linalg.inv(matrix)
        self.linear, self.offset = matrix[:3, :3].astype(np.float32), matrix[:3, 3].astype(np.float32)
        self.back, self.origin = inverse[:3, :3].astype(np.float32), inverse[:3, 3].astype(np.float32)
        self.world = self.rest @ self.linear.T + self.offset
        self.axis = int(np.argmax(np.ptp(self.world, axis=0))) if len(self.world) else 0
        self.order = np.argsort(self.world[:, self.axis], kind="stable")
        self.sorted = self.world[self.order, self.axis]
        self.current = self.rest.copy()
        self.where = self.world.copy()
        self.pushed = np.zeros(0, dtype=np.int64)
        self.moved = False
        self.calls = 0

    def pump(self, near=None, budget=None):
        self.calls += 1
        if budget is None and self.calls % SPACE:
            return len(self.dirty)
        return super().pump(near, budget)

    def grow(self, point, right=None, up=None):
        if not super().grow(point, right, up):
            return False
        self.carve()
        return True

    def candidates(self):
        low, high = self.fresh
        lo, hi = low * self.voxel, (high + 1) * self.voxel
        first = np.searchsorted(self.sorted, lo[self.axis], side="left")
        last = np.searchsorted(self.sorted, hi[self.axis], side="right")
        index = self.order[first:last]
        spot = self.world[index]
        index = index[np.all((spot >= lo) & (spot <= hi), axis=1)]
        near = self.pushed[np.all((self.where[self.pushed] >= lo) & (self.where[self.pushed] <= hi), axis=1)]
        return np.union1d(index, near)

    def carve(self):
        index = self.candidates()
        if not len(index):
            return
        spot = self.world[index]
        depth, _ = clay_sample.sample(self.tiles, self.voxel, spot)
        index, spot = index[depth < 0.0], spot[depth < 0.0]
        if not len(index):
            return
        for _ in range(PASSES):
            depth, slope = clay_sample.sample(self.tiles, self.voxel, spot)
            size = np.linalg.norm(slope, axis=1)
            push = (depth < 0.0) & (size > TINY)
            spot[push] -= (depth[push] / size[push])[:, None] * slope[push] * self.voxel
        self.where[index] = spot
        self.pushed = np.union1d(self.pushed, index)
        self.current[index] = (spot @ self.back.T + self.origin).astype(np.float32)
        self.write_points()

    def write_points(self):
        obj = bpy.data.objects.get(self.name)
        if obj is None or len(obj.data.vertices) != len(self.current):
            return False
        obj.data.attributes[POSITION].data.foreach_set("vector", self.current.ravel())
        obj.data.update_tag()
        self.moved = True
        return True

    def release(self):
        if self.moved:
            self.current[:] = self.rest
            self.where = self.world.copy()
            self.pushed = self.pushed[:0]
            self.write_points()
            self.moved = False
