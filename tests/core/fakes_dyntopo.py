class FakeDyntopoMixin:
    def setup_dyntopo(self):
        self.dyntopo = None
        self.dyntopo_calls = []
        self.dyntopo_result = None

    def with_dyntopo(self, state):
        if self.dyntopo is not None:
            state["dyntopo"] = dict(self.dyntopo)
        return state

    def dyntopo_toggle(self):
        self.dyntopo_calls.append(("toggle",))
        if self.dyntopo_result is not None:
            return self.dyntopo_result
        self.dyntopo["on"] = not self.dyntopo["on"]
        return True, None, 1

    def dyntopo_method(self, name):
        self.dyntopo_calls.append(("method", name))
        self.dyntopo["method"] = name
        return True

    def dyntopo_edge(self, world):
        self.dyntopo_calls.append(("edge", world))
        self.dyntopo["edge"] = world
        return True

    def dyntopo_percent(self, value):
        self.dyntopo_calls.append(("percent", value))
        self.dyntopo["percent"] = value
        return True
