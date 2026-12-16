class FakeVolume:
    def __init__(self, kind, radius, right, up, sign="add", solid=False):
        self.kind, self.radius, self.right, self.up, self.sign = kind, radius, right, up, sign
        self.solid, self.finished, self.result = solid, 0, (True, None)
        self.points, self.pumped, self.settled = [], [], 0
        self.frames, self.released = [], 0
        self.drawn = sign == "add"
        self.version = 0
        self.limit = None

    def full(self):
        return self.limit is not None and len(self.points) >= self.limit

    def grow(self, point, right=None, up=None):
        self.points.append(point)
        self.frames.append((right, up))
        self.version += 1

    def release(self):
        self.released += 1

    def pump(self, near=None):
        self.pumped.append(near)

    def settle(self):
        self.settled += 1

    def empty(self):
        return not self.points

    def finish(self):
        self.finished += 1
        return self.result

    def shape(self):
        vertices = list(self.points)
        return {"vertices": vertices, "faces": [(0, 0, 0)] * len(vertices), "smooth": True,
                "grown": len(self.points)}


class FakeClayMixin:
    def setup_clay(self):
        self.shapes = []
        self.shape_result = (True, None, 1)
        self.clay_result = (True, None, 3)
        self.remesh_result = (True, None)
        self.stamp_result = (True, None)
        self.clays = []
        self.remeshes = 0
        self.stamps = 0
        self.commits = 0
        self.volumes = []
        self.carving = False
        self.solids = False
        self.cells = []
        self.volume_note = None

    def clay_volume(self, kind, radius, right, up, sign="add", cell=None):
        self.cells.append(cell)
        if sign != "add" and not self.carving:
            return None
        self.volumes.append(FakeVolume(kind, radius, right, up, sign, self.solids and cell is not None))
        return self.volumes[-1]

    def shape_apply(self, shape, sign):
        self.shapes.append((shape, sign))
        return self.shape_result

    def shape_stamp(self, shape, sign):
        self.shapes.append((shape, sign))
        self.stamps += 1
        return self.stamp_result

    def clay_commit(self):
        self.commits += 1
        return 1

    def clay_create(self, shape, radius, uniform):
        self.clays.append((shape, radius, uniform))
        if self.clay_result[0]:
            self.add("Clay", (0.0, 0.0, 0.0), radius=0.1)
            self.sculpt_object = "Clay"
        return self.clay_result

    def clay_remesh(self):
        self.remeshes += 1
        return self.remesh_result
