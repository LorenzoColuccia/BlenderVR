class FakeDeformMixin:
    def setup_deform(self):
        self.deform_calls = []
        self.deform_inside = 5
        self.deform_result = (True, "Deformed 5 vertices", 1)
        self.deform_reason = None
        self.deform_modes = []
        self.deform_normal = (0.0, 0.0, 1.0)
        self.deform_pulls = 0

    def deform_why(self):
        return self.deform_reason

    def deform_probe(self, center, radius):
        self.deform_calls.append(("probe", center, radius))
        return self.deform_inside

    def deform_begin(self, center, radius, strength, kind="smooth", continuous=False):
        self.deform_calls.append(("begin", center, radius, strength))
        self.deform_modes.append((kind, continuous))
        return self.deform_inside

    def deform_pull(self):
        self.deform_pulls += 1
        return self.deform_normal

    def deform_move(self, center, rotation=None):
        self.deform_calls.append(("move", center, rotation))
        return True

    def deform_end(self):
        self.deform_calls.append(("end",))
        return self.deform_result
