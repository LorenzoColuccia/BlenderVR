import math
import unittest

import fakes
from test_clay_tool import LEVEL, ClayBase, pen

from vrmodeler.core import clay_flow, mathx
from vrmodeler.core.undolog import Entry


def tilted(x, angle, trigger=0.9):
    turn = mathx.q_from_axis_angle((0.0, 0.0, 1.0), angle)
    return fakes.hand_at((x, 0.0, 1.0), rot=mathx.q_mul(turn, LEVEL), trigger=trigger)


class CarveToolTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False
        self.tools.sign = "subtract"
        self.scene.carving = True

    def hold(self, t, x, trigger=0.9):
        self.step(t, pen(x, trigger=trigger))

    def test_a_subtract_stroke_opens_a_cutter_that_is_not_drawn(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.5)
        volume = self.scene.volumes[0]
        self.assertEqual((volume.sign, volume.drawn), ("subtract", False))
        view = self.session.view()
        self.assertEqual(view["volumes"], [])
        self.assertEqual((view["shapes"][0]["state"], view["shapes"][0]["points"]), ("active", []))
        self.assertEqual(view["shapes"][0]["sign"], "subtract")
        self.assertEqual(self.scene.stamps, 0)

    def test_the_cutter_grows_at_every_frame_and_nothing_is_laid_until_the_release(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1.0, 0.0)
        for i in range(1, 7):
            self.hold(1.0 + i * clay_flow.INTERVAL / 20.0, i * radius)
        self.assertEqual(len(self.scene.volumes[0].points), 8)
        self.assertEqual((self.scene.stamps, self.scene.commits), (0, 0))

    def test_the_release_puts_the_object_back_before_the_one_boolean_and_makes_one_undo_entry(self):
        order = []
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.5)
        volume = self.scene.volumes[0]
        volume.release = lambda: order.append("release")
        real = self.scene.shape_stamp
        self.scene.shape_stamp = lambda shape, sign: (order.append("stamp"), real(shape, sign))[1]
        self.step(3, pen(0.5))
        self.assertEqual(order, ["release", "stamp"])
        self.assertEqual(self.scene.shapes[0][1], "subtract")
        self.assertEqual((self.scene.stamps, self.scene.commits), (1, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_losing_the_hand_or_the_tool_also_gives_the_object_back_and_lays_the_cut_once(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.5)
        self.session.shape.cancel()
        self.session.shape.cancel()
        volume = self.scene.volumes[0]
        self.assertEqual((volume.released, volume.settled, self.scene.stamps), (1, 1, 1))

    def test_a_cutter_that_never_moved_the_hand_is_still_given_back(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.step(2, pen(0.0))
        self.assertEqual(self.scene.volumes[0].released, 1)

    def test_when_the_object_cannot_be_carved_the_stroke_goes_the_old_way_in_pieces(self):
        self.scene.carving = False
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(1.0 + clay_flow.INTERVAL * 1.2, 0.5)
        self.assertEqual(self.scene.volumes, [])
        self.assertGreater(self.scene.stamps, 0)
        view = self.session.view()
        self.assertEqual(view["volumes"], [])
        self.assertGreater(len(view["shapes"][0]["points"]), 0)

    def test_single_subtract_stays_a_single_stamp(self):
        self.tools.clay_single = True
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.5)
        self.assertEqual(self.scene.volumes, [])

    def test_a_too_big_cutter_is_laid_and_the_next_one_cuts_from_the_new_surface(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.scene.volumes[0].limit = 3
        self.hold(2, 0.1)
        self.hold(3, 0.2)
        first, second = self.scene.volumes
        self.assertEqual((first.released, first.settled, second.sign), (1, 1, "subtract"))
        self.assertEqual((len(self.scene.volumes), self.scene.stamps), (2, 1))
        self.hold(4, 0.3)
        self.step(5, pen(0.3))
        self.assertEqual((self.scene.stamps, self.scene.commits), (2, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_if_the_object_cannot_be_carved_after_a_roll_the_stroke_goes_on_in_pieces(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.scene.volumes[0].limit = 3
        self.scene.carving = False
        self.hold(2, 0.1)
        self.assertIsNone(self.session.shape.stroke["volume"])
        self.hold(3, 0.2)
        self.hold(4, 0.5)
        self.step(5, pen(0.5))
        self.assertEqual(self.session.errors, 0)
        self.assertGreaterEqual(self.scene.stamps, 2)
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_with_the_x_trick_an_add_tool_cuts_the_same_way(self):
        self.tools.sign = "add"
        self.session.sculpt.stroke_mode = lambda: "INVERT"
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.assertEqual(self.scene.volumes[0].sign, "subtract")


class TurnToolTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False
        self.tools.shape = "cube"

    def test_the_volume_gets_the_pose_of_the_hand_at_every_frame(self):
        self.step(0, tilted(0.0, 0.0, 0.0))
        self.step(1, tilted(0.0, 0.0))
        self.step(2, tilted(0.1, 0.5))
        self.step(3, tilted(0.2, 1.0))
        frames = self.scene.volumes[0].frames
        first = self.scene.volumes[0]
        self.assertEqual(frames[0], (first.right, first.up))
        right = [mathx.q_rotate(mathx.q_mul(mathx.q_from_axis_angle((0.0, 0.0, 1.0), a), LEVEL), (1.0, 0.0, 0.0))
                 for a in (0.0, 0.5, 1.0)]
        for found, wanted in zip(frames[-3:], right):
            self.assertTrue(all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(found[0], wanted)))

    def test_the_active_ghost_turns_with_the_hand_during_the_stroke(self):
        self.step(0, tilted(0.0, 0.0, 0.0))
        self.step(1, tilted(0.0, 0.0))
        before = self.ghost()["right"]
        self.step(2, tilted(0.1, 0.8))
        after = self.ghost()["right"]
        self.assertNotEqual(before, after)
        self.assertEqual(self.session.shape.stroke["right"], after)

    def test_a_new_volume_after_a_roll_starts_with_the_pose_the_hand_has_then(self):
        self.step(0, tilted(0.0, 0.0, 0.0))
        self.step(1, tilted(0.0, 0.0))
        self.scene.volumes[0].limit = 2
        self.step(2, tilted(0.1, 0.4))
        self.step(3, tilted(0.2, 0.9))
        second = self.scene.volumes[1]
        turn = mathx.q_from_axis_angle((0.0, 0.0, 1.0), 0.4)
        wanted = mathx.q_rotate(mathx.q_mul(turn, LEVEL), (1.0, 0.0, 0.0))
        self.assertTrue(all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(second.right, wanted)))
        self.assertNotEqual(second.right, self.ghost()["right"])


if __name__ == "__main__":
    unittest.main()
