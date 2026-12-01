import math
import unittest

import fakes
from vrmodeler.core import mathx, navigation, navtool
from vrmodeler.core.session import Session


def close(a, b, tol=1e-9):
    return mathx.distance(a, b) <= tol


class SimilarityTests(unittest.TestCase):
    def test_compose_with_inverse(self):
        sim = ((1.0, -2.0, 0.5), mathx.q_from_axis_angle((0, 0, 1), 0.7), 2.5)
        both = navigation.sim_compose(sim, navigation.sim_inverse(sim))
        p = (0.3, 0.4, -1.2)
        self.assertTrue(close(navigation.sim_apply(both, p), p))

    def test_two_hands_maps_current_to_anchors(self):
        a0, b0 = (0.0, 0.0, 1.0), (1.0, 0.0, 1.0)
        a, b = (2.0, 2.0, 1.0), (2.0, 4.0, 1.0)
        delta = navigation.two_hands(a0, b0, a, b)
        self.assertAlmostEqual(delta[2], 0.5)
        self.assertTrue(close(navigation.sim_apply(delta, a), a0))
        self.assertTrue(close(navigation.sim_apply(delta, b), b0))

    def test_turn_keeps_pivot(self):
        pivot = (3.0, 1.0, 1.7)
        delta = navigation.turn_around(pivot, 0.5)
        self.assertTrue(close(navigation.sim_apply(delta, pivot), pivot))


class NavigationToolTests(unittest.TestCase):
    def setUp(self):
        self.make(grab_boost=0.0, fly_speed=1.5)

    def make(self, **settings):
        self.nav = fakes.FakeNavigator()
        self.rig = fakes.Rig(self.nav)
        self.scene = fakes.FakeScene()
        self.session = Session(self.scene, navigator=self.nav, settings=settings)

    def step(self, t, left=None, right=None):
        return self.session.step(self.rig.frame(t, left=left, right=right))

    def test_one_hand_drags_the_world(self):
        self.step(0, right=self.rig.hand((0.0, 0.0, 1.0), squeeze=1.0))
        anchor = self.session.navigation.anchors["right"]
        self.step(1, right=self.rig.hand((1.0, 0.5, 1.0), squeeze=1.0))
        self.assertTrue(close(self.nav.sim[0], (-1.0, -0.5, 0.0)))
        self.assertTrue(close(self.rig.world((1.0, 0.5, 1.0))[0], anchor))
        self.step(2, right=self.rig.hand((1.0, 0.5, 1.0), squeeze=0.0))
        self.step(3, right=self.rig.hand((5.0, 0.5, 1.0), squeeze=0.0))
        self.assertTrue(close(self.nav.sim[0], (-1.0, -0.5, 0.0)))

    def pull(self, step_m, frames):
        self.step(0, right=self.rig.hand((0.0, 0.0, 1.0), squeeze=1.0))
        for i in range(1, frames + 1):
            self.step(i / 90.0, right=self.rig.hand((step_m * i, 0.0, 1.0), squeeze=1.0))
        return -self.nav.sim[0][0], step_m * frames

    def test_slow_pull_stays_one_to_one_with_boost(self):
        self.make(grab_boost=1.0)
        travel, hand = self.pull(0.002, 30)
        self.assertAlmostEqual(travel, hand, places=9)
        self.assertEqual(self.session.navigation.gain, 1.0)

    def test_fast_pull_travels_further_with_boost(self):
        self.make(grab_boost=1.0)
        travel, hand = self.pull(0.02, 20)
        self.assertGreater(travel, hand * 1.5)
        self.assertLessEqual(self.session.navigation.gain, navtool.GAIN_MAX)
        self.make(grab_boost=0.0)
        travel, hand = self.pull(0.02, 20)
        self.assertAlmostEqual(travel, hand, places=9)

    def test_two_hands_scale_and_turn(self):
        self.make(grab_boost=0.0, scale_world=True)
        left, right = (-0.5, 0.0, 1.0), (0.5, 0.0, 1.0)
        self.step(0, self.rig.hand(left, squeeze=1.0), self.rig.hand(right, squeeze=1.0))
        anchors = dict(self.session.navigation.anchors)
        left, right = (0.0, -1.0, 1.0), (0.0, 1.0, 1.0)
        for t in range(1, 4):
            self.step(t, self.rig.hand(left, squeeze=1.0), self.rig.hand(right, squeeze=1.0))
        self.assertAlmostEqual(self.nav.sim[2], 0.5)
        self.assertLess(mathx.q_angle(self.nav.sim[1], navigation.yaw(-math.pi / 2)), 1e-9)
        self.assertTrue(close(self.rig.world(left)[0], anchors["left"]))
        self.assertTrue(close(self.rig.world(right)[0], anchors["right"]))

    def test_two_hands_without_world_scaling_move_and_turn_only(self):
        left, right = (-0.5, 0.0, 1.0), (0.5, 0.0, 1.0)
        self.step(0, self.rig.hand(left, squeeze=1.0), self.rig.hand(right, squeeze=1.0))
        anchors = dict(self.session.navigation.anchors)
        mid0 = mathx.lerp(anchors["left"], anchors["right"], 0.5)
        left, right = (1.0, -1.0, 1.0), (1.0, 1.0, 1.0)
        for t in range(1, 4):
            self.step(t, self.rig.hand(left, squeeze=1.0), self.rig.hand(right, squeeze=1.0))
        self.assertEqual(self.nav.sim[2], 1.0)
        self.assertLess(mathx.q_angle(self.nav.sim[1], navigation.yaw(-math.pi / 2)), 1e-9)
        mid = mathx.lerp(self.rig.world(left)[0], self.rig.world(right)[0], 0.5)
        self.assertTrue(close(mid, mid0))

    def test_scale_is_clamped(self):
        self.make(grab_boost=0.0, scale_world=True)
        self.nav.low_high = (0.25, 4.0)
        self.step(0, self.rig.hand((-0.1, 0, 1), squeeze=1.0), self.rig.hand((0.1, 0, 1), squeeze=1.0))
        self.step(1, self.rig.hand((-5.0, 0, 1), squeeze=1.0), self.rig.hand((5.0, 0, 1), squeeze=1.0))
        self.assertAlmostEqual(self.nav.sim[2], 0.25)

    def test_snap_turn_with_right_stick_once_per_push(self):
        head = self.rig.world(self.rig.head)[0]
        for t in range(3):
            self.step(t, right=self.rig.hand((0.2, 0, 1), stick=(0.9, 0.0)))
        self.assertEqual(self.session.navigation.turns, 1)
        self.assertLess(mathx.q_angle(self.nav.sim[1], navigation.yaw(-navtool.TURN_ANGLE)), 1e-9)
        self.assertTrue(close(self.rig.world(self.rig.head)[0], head))
        self.step(3, right=self.rig.hand((0.2, 0, 1), stick=(0.0, 0.0)))
        self.step(4, right=self.rig.hand((0.2, 0, 1), stick=(-0.9, 0.0)))
        self.assertEqual(self.session.navigation.turns, 2)
        self.assertLess(mathx.q_angle(self.nav.sim[1], mathx.IDENTITY_Q), 1e-9)

    def test_no_turn_while_holding_world(self):
        self.step(0, right=self.rig.hand((0, 0, 1), squeeze=1.0, stick=(0.9, 0.0)))
        self.assertEqual(self.session.navigation.turns, 0)

    def test_left_stick_flies_where_the_controller_points(self):
        ahead = mathx.q_look((0.0, 1.0, 0.0))
        head = self.rig.world(self.rig.head)[0]
        for i in range(91):
            self.step(i / 90.0, left=self.rig.hand((0, 0, 1), stick=(0.0, 1.0), rot=ahead))
        moved = mathx.sub(self.rig.world(self.rig.head)[0], head)
        self.assertTrue(close(moved, (0.0, 1.5, 0.0), 1e-6))
        self.assertEqual(self.session.navigation.turns, 0)

    def test_no_fly_while_left_hand_holds_an_object(self):
        self.scene.add("Cube", (0.0, 0.0, 1.0))
        for i in range(10):
            self.step(i / 90.0, left=self.rig.hand((0, 0, 1), squeeze=1.0, stick=(0.0, 1.0)))
        self.assertEqual(self.nav.sim[0], (0.0, 0.0, 0.0))

    def test_stick_curve(self):
        self.assertEqual(navtool.stick_curve(0.1), 0.0)
        self.assertAlmostEqual(navtool.stick_curve(-1.0), -1.0)
        self.assertLess(navtool.stick_curve(0.5), 0.5)

    def test_stick_click_resets(self):
        self.step(0, right=self.rig.hand((0, 0, 1), squeeze=1.0))
        self.step(1, right=self.rig.hand((2, 0, 1), squeeze=1.0))
        self.step(2, right=self.rig.hand((2, 0, 1), squeeze=1.0, stick_click=1.0))
        self.assertEqual(self.nav.sim, navigation.IDENTITY)
        self.assertEqual(self.session.navigation.anchors, {})

    def test_world_grab_only_when_nothing_is_near(self):
        self.scene.add("Cube", (0.0, 0.0, 1.0))
        self.step(0, right=self.rig.hand((0.0, 0.0, 1.0), squeeze=1.0))
        self.assertEqual(self.session.navigation.anchors, {})
        self.assertEqual(self.session.grab.view()["held"], {"right": ["Cube"]})

    def test_without_navigator_nothing_happens(self):
        self.nav.enabled = False
        events = self.step(0, right=self.rig.hand((0, 0, 1), squeeze=1.0))
        self.assertEqual([e.button for e in events], ["squeeze"])
        self.assertEqual(self.nav.sets, 0)
        self.assertIsNone(self.session.navigation.view()["nav_scale"])

if __name__ == "__main__":
    unittest.main()
