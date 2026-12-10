import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from fakes_collections import FakeCollectionMixin
from fakes_edit import FakeEditMixin
from fakes_file import FakeFileMixin
from fakes_look import FakeLookMixin
from fakes_deform import FakeDeformMixin
from fakes_modeling import FakeModelingMixin
from fakes_nav import FakeNavigator, Rig
from fakes_sculpt import FakeSculptMixin
from vrmodeler.core import mathx
from vrmodeler.core.inputs import Frame, Hand

CORNERS = ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1),
           (1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1))


class FakeScene(FakeEditMixin, FakeLookMixin, FakeCollectionMixin, FakeModelingMixin,
                FakeDeformMixin, FakeFileMixin, FakeSculptMixin):
    def __init__(self):
        self.setup_edit()
        self.setup_look()
        self.setup_collections()
        self.setup_modeling()
        self.objects = {}
        self.undo_steps = []
        self.selection = []
        self.sculpt_object = None
        self.dabs = []
        self.dab_modes = []
        self.sculpt_calls = []
        self.dab_ok = True
        self.hit_distance = None
        self.hit_normal = (0.0, 0.0, 1.0)
        self.brush_kind = "DRAW"
        self.brush = {"name": "Draw", "strength": 0.5, "direction": "ADD",
                      "mirror": [False, False, False]}
        self.mode_ok = True
        self.panel_calls = []
        self.catalog = [("Add & Subtract", ["Draw", "Clay"]), ("Transform", ["Grab", "Snake Hook"])]
        self.line_ok = True
        self.lines = []
        self.shapes = []
        self.shape_result = (True, None, 1)
        self.clay_result = (True, None, 3)
        self.remesh_result = (True, None)
        self.clays = []
        self.remeshes = 0

    def add(self, name, loc, radius=0.1, rot=mathx.IDENTITY_Q):
        self.objects[name] = {"pose": (tuple(loc), tuple(rot)), "radius": radius,
                              "scale": (1.0, 1.0, 1.0)}

    def get_pose(self, name):
        return self.objects[name]["pose"]

    def set_pose(self, name, pose):
        self.objects[name]["pose"] = (tuple(pose[0]), tuple(pose[1]))

    def get_scale(self, name):
        return self.objects[name]["scale"]

    def set_transform(self, name, loc, rot, scale):
        self.objects[name]["pose"] = (tuple(loc), tuple(rot))
        self.objects[name]["scale"] = tuple(scale)

    def gap(self, name, point):
        obj = self.objects[name]
        return mathx.distance(point, obj["pose"][0]) - obj["radius"]

    def nearest(self, point, radius):
        best = None
        for name, obj in self.objects.items():
            gap = mathx.distance(point, obj["pose"][0]) - obj["radius"]
            if gap <= radius and (best is None or gap < best[0]):
                best = (gap, name)
        return None if best is None else best[1]

    def pick(self, origin, direction):
        best = None
        for name, obj in self.objects.items():
            to_center = mathx.sub(obj["pose"][0], origin)
            along = mathx.dot(to_center, direction)
            if along <= 0.0:
                continue
            closest = mathx.add(origin, mathx.mul(direction, along))
            if mathx.distance(closest, obj["pose"][0]) <= obj["radius"]:
                if best is None or along < best[0]:
                    best = (along, name)
        return None if best is None else best[1]

    def selected(self):
        return list(self.selection)

    def select_only(self, name):
        self.selection = [name]

    def deselect_all(self):
        self.selection = []

    def box(self, name):
        center = self.objects[name]["pose"][0]
        r = self.objects[name]["radius"]
        return [mathx.add(center, mathx.mul(c, r)) for c in CORNERS]

    def undo_push(self, label):
        if self.sculpt_object is not None or self.edit_object is not None:
            return False
        self.undo_steps.append(label)
        return True

    def sculpt_target(self):
        return self.sculpt_object

    def sculpt_brush(self):
        return self.brush_kind

    def panel_state(self):
        name = self.active_name()
        state = {"mode": self.current_mode(), "can_edit": name is not None, "object": name}
        if self.edit_object is not None:
            state.update(self.edit_state())
        if self.sculpt_object is not None:
            state.update(voxel=self.voxel, voxel_grid=self.voxel_grid(), brush=self.brush["name"],
                         strength=self.brush["strength"],
                         direction=self.brush["direction"], mirror=tuple(self.brush["mirror"]))
        return self.with_extras(state)

    def voxel_faces(self, world):
        self.faces_asked = getattr(self, "faces_asked", 0) + 1
        return 1000.0 / (world * 100.0) ** 2

    def voxel_grid(self):
        size = self.voxel
        center = self.objects.get(self.sculpt_object, {"pose": ((0.0, 0.0, 0.0),)})["pose"][0]
        return {"cell": ((size, 0.0, 0.0), (0.0, size, 0.0), (0.0, 0.0, size)),
                "origin": (0.0, 0.0, 0.0), "center": center}

    def brush_catalog(self):
        return self.catalog

    def line_gesture(self, tool, origin, forward, up):
        self.lines.append((tool, origin, forward, up))
        return self.line_ok

    def shape_apply(self, shape, sign):
        self.shapes.append((shape, sign))
        return self.shape_result

    def clay_create(self, shape, radius, uniform):
        self.clays.append((shape, radius, uniform))
        if self.clay_result[0]:
            self.add("Clay", (0.0, 0.0, 0.0), radius=0.1)
            self.sculpt_object = "Clay"
        return self.clay_result

    def clay_remesh(self):
        self.remeshes += 1
        return self.remesh_result

    def set_brush(self, name):
        self.panel_calls.append(("brush", name))
        self.brush["name"] = name
        return True

    def set_strength(self, value):
        self.brush["strength"] = value

    def flip_direction(self):
        self.brush["direction"] = "SUBTRACT" if self.brush["direction"] == "ADD" else "ADD"
        return True

    def set_mirror(self, axis, on):
        self.brush["mirror"][axis] = on

    def set_mode(self, mode):
        self.panel_calls.append(("mode", mode))
        if not self.mode_ok:
            return False
        name = (self.selection or ["Blob"])[0]
        self.sculpt_object = name if mode == "SCULPT" else None
        self.edit_object = name if mode == "EDIT" else None
        return True


def hand_at(loc, rot=mathx.IDENTITY_Q, squeeze=0.0, trigger=0.0, aim=None, stick=(0.0, 0.0)):
    pose = (tuple(loc), tuple(rot))
    return Hand(grip=pose, aim=aim or pose, squeeze=squeeze, trigger=trigger,
                stick=stick, active=True)


def frame(t, right=None, left=None):
    return Frame(t=t, right=right or Hand(), left=left or Hand())


def open_menu(test):
    test.session.menu.pinned = True
