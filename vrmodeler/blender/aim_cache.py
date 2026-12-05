import time

import numpy as np

from . import meshdata, surface
from .aim_tree import AimTree

MAX_VERTICES = 1000000
RECHECK = 5.0


def usable(obj):
    mesh = obj.data
    return (len(mesh.vertices) <= MAX_VERTICES and mesh.shape_keys is None
            and not any(modifier.show_viewport for modifier in obj.modifiers)
            and not obj.use_dynamic_topology_sculpting)


class AimMesh:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.tree = AimTree()
        self.key = self.version = self.triangles = self.positions = None
        self.checked = 0.0

    def current(self, obj, stroking):
        mesh = obj.data
        key = (obj.name, len(mesh.vertices), len(mesh.polygons))
        version = surface.STATE["version"]
        now = self.clock()
        if key != self.key:
            self.load(obj, key, version, now)
        elif not stroking and (version != self.version or now - self.checked >= RECHECK):
            self.refit(obj, version, now)
        return self.tree

    def load(self, obj, key, version, now):
        self.positions, self.triangles = meshdata.geometry(obj)
        self.tree.build(self.positions, self.triangles)
        self.key, self.version, self.checked = key, version, now

    def refit(self, obj, version, now):
        positions, _ = meshdata.geometry(obj, self.triangles)
        if not np.array_equal(positions, self.positions):
            self.tree.fit(positions)
            self.positions = positions
        self.version, self.checked = version, now
