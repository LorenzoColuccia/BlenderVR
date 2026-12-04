class FakeDeformMixin:
    def setup_deform(self):
        self.deform_calls = []
        self.deform_inside = 5
        self.deform_result = (True, "Deformed 5 vertices", 1)
        self.deform_reason = None

    def deform_why(self):
        return self.deform_reason

    def deform_probe(self, center, radius):
        self.deform_calls.append(("probe", center, radius))
        return self.deform_inside

    def deform_begin(self, center, radius, strength):
        self.deform_calls.append(("begin", center, radius, strength))
        return self.deform_inside

    def deform_move(self, center, rotation=None):
        self.deform_calls.append(("move", center, rotation))
        return True

    def deform_end(self):
        self.deform_calls.append(("end",))
        return self.deform_result
