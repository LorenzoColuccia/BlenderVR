from . import dyntopo_ops


class DyntopoScene:
    def dyntopo_toggle(self):
        return dyntopo_ops.toggle()

    def dyntopo_method(self, name):
        return dyntopo_ops.set_method(name)

    def dyntopo_edge(self, world):
        return dyntopo_ops.set_edge(world)

    def dyntopo_percent(self, value):
        return dyntopo_ops.set_percent(value)
