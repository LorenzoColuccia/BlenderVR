class FakeMultiresMixin:
    def setup_multires(self):
        self.multires = None
        self.multires_calls = []
        self.subdivide_result = None

    def with_multires(self, state):
        if self.multires is not None:
            state["multires"] = dict(self.multires)
        return state

    def multires_subdivide(self, kind):
        self.multires_calls.append(("subdivide", kind))
        if self.subdivide_result is not None:
            return self.subdivide_result
        info = self.multires
        info["total"] += 1
        info["sculpt"] = info["view"] = info["total"]
        info["faces"] *= 4
        return True, None, 1

    def multires_step(self, which, delta):
        self.multires_calls.append(("step", which, delta))
        info = self.multires
        if info is None or not info["total"]:
            return False, "No Multires levels yet: use Subdivide", 0
        target = max(0, min(info["total"], info[which] + delta))
        if target == info[which]:
            return False, f"{which.title()} level is already the limit", 0
        info[which] = target
        return True, f"{which.title()} level {target}/{info['total']}", 1
