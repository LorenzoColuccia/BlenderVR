from . import color_ops


class ColorScene:
    def set_paint_color(self, rgb):
        return color_ops.set_color(rgb)

    def paint_fill(self):
        return color_ops.fill()

    def paint_pick(self, origin, direction):
        return color_ops.pick(origin, direction)
