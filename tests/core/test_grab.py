import math
import unittest

import fakes
from vrmodeler.core import mathx
from vrmodeler.core.session import Session


class GrabTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Cube", (0.0, 0.0, 1.0), radius=0.1)
        self.scene.add("Far", (0.0, 0.0, -5.0), radius=0.5)
        self.pulses = []
        self.session = Session(self.scene, haptics=lambda *a: self.pulses.append(a))

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def test_near_grab_follows_hand_and_commits(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95)))
        self.assertEqual(self.session.grab.view()["hover"], {"right": "Cube"})
        self.step(1, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        turn = mathx.q_from_axis_angle((0, 0, 1), math.pi / 2)
        self.step(2, fakes.hand_at((1.0, 0.0, 0.95), rot=turn, squeeze=1.0))
        loc, rot = self.scene.get_pose("Cube")
        self.assertTrue(mathx.distance(loc, (1.0, 0.0, 1.0)) < 1e-9)
        self.assertLess(mathx.q_angle(rot, turn), 1e-6)
        self.assertEqual(self.scene.undo, [])
        self.step(3, fakes.hand_at((1.0, 0.0, 0.95), rot=turn, squeeze=0.0))
        self.assertEqual(self.scene.undo, ["VR Move Object"])
        self.assertEqual(self.scene.selected, ["Cube"])
        self.assertEqual([p[0] for p in self.pulses], ["right", "right"])

    def test_ray_grab_when_nothing_is_near(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.0), squeeze=1.0))
        self.assertEqual(self.session.grab.view()["held"], {"right": "Far"})

    def test_same_object_cannot_be_held_twice(self):
        near = (0.0, 0.0, 0.95)
        self.step(0, fakes.hand_at(near, squeeze=1.0), fakes.hand_at(near, squeeze=1.0))
        self.assertEqual(len(self.session.grab.view()["held"]), 1)

    def test_close_without_commit_restores(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        self.step(1, fakes.hand_at((3.0, 0.0, 0.95), squeeze=1.0))
        self.session.close(commit=False)
        self.assertEqual(self.scene.get_pose("Cube")[0], (0.0, 0.0, 1.0))
        self.assertEqual(self.scene.undo, [])

    def test_close_with_commit_keeps_position(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        self.step(1, fakes.hand_at((3.0, 0.0, 0.95), squeeze=1.0))
        self.session.close(commit=True)
        self.assertTrue(mathx.distance(self.scene.get_pose("Cube")[0], (3.0, 0.0, 1.0)) < 1e-9)
        self.assertEqual(self.scene.undo, ["VR Move Object"])

    def test_nothing_to_grab(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.0), rot=mathx.q_look((1, 0, 0)), squeeze=1.0))
        self.assertEqual(self.session.grab.view()["held"], {})
        self.assertEqual(self.pulses, [])


if __name__ == "__main__":
    unittest.main()
