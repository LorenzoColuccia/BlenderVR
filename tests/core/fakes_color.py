class FakeColorMixin:
    def setup_color(self):
        self.paint = None
        self.paint_calls = []
        self.fill_result = (True, "Filled 10 vertices with #D93636", 1)
        self.pick_result = ((0.2, 0.4, 0.6), "Picked #336699")

    def with_paint(self, state):
        if self.paint is not None:
            state["paint"] = dict(self.paint)
        return state

    def set_paint_color(self, rgb):
        self.paint_calls.append(("color", tuple(rgb)))
        if self.paint is not None:
            self.paint["color"] = tuple(rgb)
        return True

    def paint_fill(self):
        self.paint_calls.append(("fill",))
        return self.fill_result

    def paint_pick(self, origin, direction):
        self.paint_calls.append(("pick", origin, direction))
        rgb, text = self.pick_result
        if rgb is not None and self.paint is not None:
            self.paint["color"] = rgb
        return rgb, text
