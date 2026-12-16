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
