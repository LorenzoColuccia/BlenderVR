class FakeSculptMixin:
    surface_z = None
    touch_anywhere = False
    surface_normal = (0.0, 0.0, 1.0)

    def sculpt_hit(self, origin, direction):
        if self.hit_distance is None:
            return None
        return self.hit_distance, self.hit_normal

    def sculpt_touch(self, center, radius):
        if self.touch_anywhere:
            return tuple(center), self.surface_normal, 0.0
        if self.surface_z is None:
            return None
        gap = abs(center[2] - self.surface_z)
        if gap >= radius:
            return None
        return (center[0], center[1], self.surface_z), self.surface_normal, gap

    def sculpt_begin(self):
        self.sculpt_calls.append("begin")

    def sculpt_dab(self, points, pressure, radius, eye, mode="NORMAL"):
        self.dabs.append((list(points), pressure, radius, eye))
        self.dab_modes.append(mode)
        return self.dab_ok

    def sculpt_end(self):
        self.sculpt_calls.append("end")
