import math
import unittest

import fakes

from vrmodeler.core import gizmo_math, mathx
from vrmodeler.core.session import Session

PIVOT = (0.0, 1.0, 1.0)
SIZE = gizmo_math.LENGTH
HEAD = SIZE * 0.9
BOX = SIZE * gizmo_math.BOX_AT
RING = SIZE * gizmo_math.RING
SIDE = (0.1, -0.5, 1.3)
ABOVE = (0.1, 0.7, 2.2)
Z = (0.0, 0.0, 1.0)


def near(offset, pivot=PIVOT):
    return mathx.add(pivot, offset)


def ring_at(angle, pivot=PIVOT):
    return near((RING * math.cos(angle), RING * math.sin(angle), 0.0), pivot)


class GizmoCase(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", PIVOT, radius=0.3)
        self.scene.add("Other", (1.0, 1.0, 1.0), radius=0.3)
        self.scene.selection = ["Blob"]
        self.pulses = []
        self.session = Session(self.scene, haptics=lambda *args: self.pulses.append(args))
        self.session.tool_state.gizmo = "local"
        self.t = 0

    def point(self, target, trigger=0.0, eye=SIDE):
        self.t += 1
        aim = (eye, mathx.q_look(mathx.sub(target, eye)))
        hand = fakes.hand_at(eye, aim=aim, trigger=trigger)
        return self.session.step(fakes.frame(self.t, right=hand))

    def drag(self, *path, eye=SIDE):
        self.point(path[0], eye=eye)
        self.point(path[0], 1.0, eye=eye)
        for target in path[1:]:
            self.point(target, 1.0, eye=eye)

    def gizmo(self):
        found = self.session.view()["gizmos"]
        return found[0] if found else None
