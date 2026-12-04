from . import multires_ops, steps


class MultiresScene:
    def multires_subdivide(self, kind):
        return multires_ops.subdivide(kind)

    def multires_step(self, which, delta):
        done, text, count = multires_ops.step(which, delta)
        if done and not steps.push("Multires level"):
            count = 0
        return done, text, count
