import math
import unittest

import fakes

from vrmodeler.core import mathx, navigation, overlay, pivot
from vrmodeler.core.session import Session

UP = (0.0, 0.0, 1.0)
HEAD = (1.0, 0.0, 1.6)
THIRTY = math.radians(30.0)


def close(a, b, tol=1e-6):
    return mathx.distance(a, b) <= tol


def turned(angle):
    return mathx.q_from_axis_angle(UP, angle)


class YawTests(unittest.TestCase):
    def test_the_twist_about_the_vertical_axis_is_signed(self):
        for angle in (0.0, 0.4, -0.4, 3.0, -3.0):
            self.assertAlmostEqual(navigation.yaw_of(turned(angle)), angle, places=9)

    def test_the_same_rotation_written_with_a_negative_w_gives_the_same_angle(self):
        q = turned(2.0)
        flipped = tuple(-c for c in q)
        self.assertAlmostEqual(navigation.yaw_of(flipped), 2.0, places=9)

    def test_a_tilt_has_no_yaw(self):
        tilt = mathx.q_from_axis_angle((1.0, 0.0, 0.0), 0.8)
        self.assertAlmostEqual(navigation.yaw_of(tilt), 0.0, places=9)


class PivotTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("A", (2.0, 0.0, 1.0))
        self.scene.add("B", (4.0, 2.0, 3.0))

    def test_nothing_selected_means_the_world_origin(self):
        self.assertEqual(pivot.view_pivot(self.scene), (0.0, 0.0, 0.0))

    def test_the_selected_object_or_the_centre_of_a_group(self):
        self.scene.selection = ["A"]
        self.assertEqual(pivot.view_pivot(self.scene), (2.0, 0.0, 1.0))
        self.scene.selection = ["A", "B"]
        self.assertEqual(pivot.view_pivot(self.scene), (3.0, 1.0, 2.0))

    def test_the_sculpted_object_when_nothing_is_selected(self):
        self.scene.sculpt_object = "B"
        self.assertEqual(pivot.view_pivot(self.scene), (4.0, 2.0, 3.0))

    def test_the_marker_is_three_lines_crossing_at_the_pivot(self):
        found = pivot.segments({"point": (1.0, 2.0, 3.0), "size": 0.1})
        self.assertEqual(len(found), 3)
        for color, ends, depth in found:
            self.assertEqual((color, depth), (pivot.COLOR, False))
            self.assertTrue(close(mathx.mul(mathx.add(*ends), 0.5), (1.0, 2.0, 3.0)))


class WorldTurnTests(unittest.TestCase):
    def setUp(self):
        self.nav = fakes.FakeNavigator()
        self.rig = fakes.Rig(self.nav, head=HEAD)
        self.scene = fakes.FakeScene()
        self.session = Session(self.scene, navigator=self.nav, settings={"grab_boost": 0.0})
        self.t = 0

    def step(self, left=None, right=None):
        self.t += 1
        self.session.step(self.rig.frame(self.t, left=left, right=right))

    def right(self, at=(0.3, 0.0, 1.0), angle=0.0, squeeze=1.0, stick=(0.0, 0.0)):
        return self.rig.hand(at, squeeze=squeeze, stick=stick, rot=turned(angle))

    def head(self):
        return self.rig.world(self.rig.head)[0]

    def test_turning_the_right_controller_anticlockwise_moves_the_camera_clockwise(self):
        self.step(right=self.right())
        self.step(right=self.right(angle=THIRTY))
        self.assertAlmostEqual(navigation.yaw_of(self.nav.sim[1]), -THIRTY, places=6)
        self.assertTrue(close(self.head(), (math.cos(THIRTY), -math.sin(THIRTY), 1.6)))

    def test_turning_it_clockwise_moves_the_camera_anticlockwise(self):
        self.step(right=self.right())
        self.step(right=self.right(angle=-THIRTY))
        self.assertAlmostEqual(navigation.yaw_of(self.nav.sim[1]), THIRTY, places=6)
        self.assertTrue(close(self.head(), (math.cos(THIRTY), math.sin(THIRTY), 1.6)))

    def test_the_camera_goes_round_the_world_origin_without_a_selection(self):
        self.step(right=self.right())
        self.step(right=self.right(angle=THIRTY))
        self.assertAlmostEqual(mathx.length(self.head()), mathx.length(HEAD), places=9)
        self.assertTrue(close(self.head(), (math.cos(THIRTY), -math.sin(THIRTY), 1.6)))

    def test_the_camera_goes_round_the_selected_object(self):
        self.scene.add("Cube", (2.0, 0.0, 1.0), radius=0.1)
        self.scene.selection = ["Cube"]
        self.step(right=self.right())
        self.step(right=self.right(angle=THIRTY))
        cube = (2.0, 0.0, 1.0)
        arm = mathx.sub(HEAD, cube)
        want = mathx.add(cube, mathx.q_rotate(turned(-THIRTY), arm))
        self.assertTrue(close(self.head(), (want[0], want[1], 1.6)))
        self.assertAlmostEqual(mathx.distance(self.head(), cube),
                               mathx.distance(HEAD, cube), places=9)

    def test_a_steady_hand_does_not_drift(self):
        self.step(right=self.right())
        self.step(right=self.right(angle=THIRTY))
        sim = self.nav.sim
        for _ in range(5):
            self.step(right=self.right(angle=THIRTY))
        self.assertTrue(close(self.nav.sim[0], sim[0], 1e-9))
        self.assertLess(mathx.q_angle(self.nav.sim[1], sim[1]), 1e-9)

    def test_many_small_turns_add_up_to_the_whole_turn(self):
        self.step(right=self.right())
        for i in range(1, 31):
            self.step(right=self.right(angle=math.radians(i)))
        self.assertAlmostEqual(navigation.yaw_of(self.nav.sim[1]), -THIRTY, places=6)

    def test_moving_and_turning_together_do_both(self):
        self.step(right=self.right(at=(0.0, 0.0, 1.0)))
        self.step(right=self.right(at=(1.0, 0.5, 1.0), angle=THIRTY))
        self.assertAlmostEqual(navigation.yaw_of(self.nav.sim[1]), -THIRTY, places=6)
        self.assertTrue(close(self.nav.sim[0], (-1.0, -0.5, 0.0)))

    def test_tilting_the_controller_does_not_turn_the_world(self):
        tilt = mathx.q_from_axis_angle((1.0, 0.0, 0.0), 0.8)
        self.step(right=self.right())
        self.step(right=self.rig.hand((0.3, 0.0, 1.0), squeeze=1.0, rot=tilt))
        self.assertLess(mathx.q_angle(self.nav.sim[1], mathx.IDENTITY_Q), 1e-9)

    def test_the_left_hand_moves_the_world_but_does_not_turn_it(self):
        self.step(left=self.rig.hand((0.0, 0.0, 1.0), squeeze=1.0))
        self.step(left=self.rig.hand((1.0, 0.0, 1.0), squeeze=1.0, rot=turned(THIRTY)))
        self.assertTrue(close(self.nav.sim[0], (-1.0, 0.0, 0.0)))
        self.assertLess(mathx.q_angle(self.nav.sim[1], mathx.IDENTITY_Q), 1e-9)

    def test_with_both_hands_the_wrist_does_not_matter(self):
        self.step(left=self.rig.hand((-0.5, 0.0, 1.0), squeeze=1.0), right=self.right(at=(0.5, 0.0, 1.0)))
        self.step(left=self.rig.hand((-0.5, 0.0, 1.0), squeeze=1.0),
                  right=self.right(at=(0.5, 0.0, 1.0), angle=THIRTY))
        self.assertEqual(self.nav.sim, navigation.IDENTITY)

    def test_the_sticks_move_nothing(self):
        for value in ((0.0, 1.0), (1.0, 0.0), (-1.0, -1.0)):
            self.step(left=self.rig.hand((0.0, 0.0, 1.0), stick=value),
                      right=self.right(squeeze=0.0, stick=value))
        self.assertEqual(self.nav.sim, navigation.IDENTITY)
        self.assertEqual(self.nav.sets, 0)

    def test_the_pivot_is_taken_when_the_grip_starts(self):
        self.scene.add("Cube", (2.0, 0.0, 1.0), radius=0.1)
        self.scene.selection = ["Cube"]
        self.step(right=self.right())
        self.scene.selection = []
        self.step(right=self.right(angle=THIRTY))
        arm = mathx.sub(HEAD, (2.0, 0.0, 1.0))
        want = mathx.add((2.0, 0.0, 1.0), mathx.q_rotate(turned(-THIRTY), arm))
        self.assertTrue(close(self.head(), (want[0], want[1], 1.6)))

    def test_the_marker_shows_while_the_right_hand_alone_holds_the_world(self):
        self.assertEqual(self.session.view()["nav_pivot"], [])
        self.step(right=self.right())
        found = self.session.view()["nav_pivot"]
        self.assertEqual(found, [{"point": mathx.ORIGIN, "size": pivot.SIZE}])
        lines = [s for s in overlay.segments(self.session.view()) if s[0] == pivot.COLOR]
        self.assertEqual(len(lines), 3)
        self.step(right=self.right(squeeze=0.0))
        self.assertEqual(self.session.view()["nav_pivot"], [])
        self.step(left=self.rig.hand((0.0, 0.0, 1.0), squeeze=1.0))
        self.assertEqual(self.session.view()["nav_pivot"], [])


if __name__ == "__main__":
    unittest.main()
