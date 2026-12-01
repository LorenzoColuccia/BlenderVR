import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from vrmodeler.core import mathx
from vrmodeler.core.inputs import Frame, Hand


class FakeScene:
    def __init__(self):
        self.objects = {}
        self.undo = []
        self.selected = []

    def add(self, name, loc, radius=0.1, rot=mathx.IDENTITY_Q):
        self.objects[name] = {"pose": (tuple(loc), tuple(rot)), "radius": radius}

    def get_pose(self, name):
        return self.objects[name]["pose"]

    def set_pose(self, name, pose):
        self.objects[name]["pose"] = (tuple(pose[0]), tuple(pose[1]))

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

    def select(self, name):
        self.selected.append(name)

    def undo_push(self, label):
        self.undo.append(label)


def hand_at(loc, rot=mathx.IDENTITY_Q, squeeze=0.0, trigger=0.0, aim=None):
    pose = (tuple(loc), tuple(rot))
    return Hand(grip=pose, aim=aim or pose, squeeze=squeeze, trigger=trigger, active=True)


def frame(t, right=None, left=None):
    return Frame(t=t, right=right or Hand(), left=left or Hand())
