from fakes_color import FakeColorMixin
from fakes_dyntopo import FakeDyntopoMixin
from fakes_multires import FakeMultiresMixin

from vrmodeler.core import array_spec


class FakeModelingMixin(FakeColorMixin, FakeMultiresMixin, FakeDyntopoMixin):
    def with_extras(self, state):
        return self.with_dyntopo(self.with_multires(self.with_paint(state)))

    def set_origins(self, items):
        self.origin_calls.append(list(items))
        for name, point in items:
            pose = self.objects[name]["pose"]
            self.objects[name]["pose"] = (tuple(point), pose[1])
        return bool(items) and self.origin_result

    def depth(self, name):
        return self.depths.get(name, 0)

    def place_shape(self, kind, sign, center, axes, size):
        self.placements.append((kind, sign, center, axes, size))
        return self.place_result

    def mirror_frame(self):
        return self.mirror

    def axis_colors(self):
        return None

    def brush_look(self):
        return dict(self.brush_ring)

    def setup_modeling(self):
        self.brush_ring = {"sign": None, "strength": None}
        self.mirror = None
        self.placements = []
        self.place_result = (True, None, 1)
        self.origin_calls = []
        self.origin_result = True
        self.depths = {}
        self.knives = []
        self.knife_result = (True, None, 2)
        self.booleans = []
        self.boolean_result = (True, "Bool +: A with B")
        self.setup_array()
        self.setup_deform()
        self.setup_file()
        self.setup_color()
        self.setup_multires()
        self.setup_dyntopo()

    def knife_cut(self, points, hint, scale):
        self.knives.append((points, hint, scale))
        return self.knife_result

    def boolean(self, operation):
        self.booleans.append(operation)
        return self.boolean_result

    def setup_array(self):
        self.array = None
        self.array_calls = []
        self.array_result = (True, "Array Linear: 3 copies")

    def array_state(self):
        return None if self.array is None else dict(self.array)

    def array_start(self, mode):
        self.array_calls.append(("start", mode))
        if self.array_result[0]:
            self.array = dict(array_spec.clean(self.array or {}), mode=mode, size=0.5)
        return self.array_result

    def array_set(self, prop, value):
        self.array_calls.append(("set", prop, value))
        if self.array is None:
            return False, "Start an array first"
        self.array[prop] = value
        return True, None

    def array_apply(self):
        self.array_calls.append(("apply",))
        self.array = None
        return True, "Array applied"

    def array_remove(self):
        self.array_calls.append(("remove",))
        self.array = None
        return True, "Array removed"
