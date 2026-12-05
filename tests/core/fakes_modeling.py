class FakeModelingMixin:
    def setup_modeling(self):
        self.knives = []
        self.knife_result = (True, None, 2)
        self.booleans = []
        self.boolean_result = (True, "Bool +: A with B")

    def knife_cut(self, points, hint, scale):
        self.knives.append((points, hint, scale))
        return self.knife_result

    def boolean(self, operation):
        self.booleans.append(operation)
        return self.boolean_result
