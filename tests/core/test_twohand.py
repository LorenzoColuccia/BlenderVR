import math
import unittest

import fakes
from vrmodeler.core import mathx, twohand
from vrmodeler.core.session import Session


def close(a, b, tol=1e-9):
    return mathx.distance(a, b) <= tol


class PairMathTests(unittest.TestCase):
    def test_q_between(self):
        for a, b in [((1, 0, 0), (0, 1, 0)), ((0, 0, 1), (0, 0, -1)), ((1, 2, 3), (1, 2, 3))]:
            q = mathx.q_between(a, b)
            self.assertTrue(close(mathx.q_rotate(q, mathx.normalize(a)), mathx.normalize(b), 1e-9))

    def test_spread_and_turn(self):
        t = twohand.pair_transform((-1, 0, 0), (1, 0, 0), (0, -2, 0), (0, 2, 0))
        self.assertAlmostEqual(t[3], 2.0)
        loc, rot, scale = twohand.apply(t, (1, 0, 0), mathx.IDENTITY_Q, (1, 1, 1))
        self.assertTrue(close(loc, (0, 2, 0)))
        self.assertEqual(scale, (2.0, 2.0, 2.0))
        self.assertLess(mathx.q_angle(rot, mathx.q_from_axis_angle((0, 0, 1), math.pi / 2)), 1e-9)

    def test_degenerate_span(self):
        t = twohand.pair_transform((0, 0, 0), (0, 0, 0), (1, 0, 0), (2, 0, 0))
        self.assertEqual(t[3], 1.0)
        self.assertEqual(t[2], mathx.IDENTITY_Q)


class TwoHandGrabTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Cube", (0.0, 0.0, 1.0), radius=0.1)
        self.scene.add("Ball", (2.0, 0.0, 1.0), radius=0.1)
        self.nav = fakes.FakeNavigator()
        self.session = Session(self.scene, navigator=self.nav)

    def step(self, t, right, left):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def test_second_hand_scales_the_held_object(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0), fakes.hand_at((-0.3, 0.0, 0.95)))
        self.step(1, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0),
                  fakes.hand_at((-0.3, 0.0, 0.95), squeeze=1.0))
        self.assertEqual(self.session.navigation.anchors, {})
        self.step(2, fakes.hand_at((0.15, 0.0, 0.95), squeeze=1.0),
                  fakes.hand_at((-0.45, 0.0, 0.95), squeeze=1.0))
        self.assertTrue(close(self.scene.get_scale("Cube"), (2.0, 2.0, 2.0)))
        self.assertEqual(self.session.grab.view()["scaling"], {"left": 2.0})
        self.step(3, fakes.hand_at((0.15, 0.0, 0.95), squeeze=1.0), fakes.hand_at((-0.45, 0.0, 0.95)))
        before = self.scene.get_pose("Cube")[0]
        self.step(4, fakes.hand_at((0.25, 0.0, 0.95), squeeze=1.0), fakes.hand_at((-0.45, 0.0, 0.95)))
        self.assertTrue(close(self.scene.get_pose("Cube")[0], mathx.add(before, (0.1, 0.0, 0.0))))
        self.step(5, fakes.hand_at((0.25, 0.0, 0.95)), fakes.hand_at((-0.45, 0.0, 0.95)))
        last = self.session.commands.history[-1]
        self.assertEqual(last["name"], "object.set_transforms")
        self.assertTrue(close(last["params"]["items"][0][3], (2.0, 2.0, 2.0)))
        self.assertEqual(self.scene.undo_steps, ["VR Select", "VR Transform"])

    def test_second_hand_near_other_object_grabs_it(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0), fakes.hand_at((2.0, 0.0, 0.95)))
        self.step(1, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0),
                  fakes.hand_at((2.0, 0.0, 0.95), squeeze=1.0))
        self.assertEqual(self.session.grab.view()["held"], {"right": ["Cube"], "left": ["Ball"]})
        self.assertIsNone(self.session.grab.pair)

    def test_cancel_restores_scale(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0), fakes.hand_at((-0.3, 0.0, 0.95)))
        self.step(1, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0),
                  fakes.hand_at((-0.3, 0.0, 0.95), squeeze=1.0))
        self.step(2, fakes.hand_at((0.3, 0.0, 0.95), squeeze=1.0),
                  fakes.hand_at((-0.6, 0.0, 0.95), squeeze=1.0))
        self.session.close(commit=False)
        self.assertEqual(self.scene.get_scale("Cube"), (1.0, 1.0, 1.0))
        self.assertEqual(self.scene.get_pose("Cube")[0], (0.0, 0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
