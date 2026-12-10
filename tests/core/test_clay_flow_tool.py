import unittest

import fakes
from test_clay_tool import ClayBase, pen

from vrmodeler.core import clay_flow, mathx
from vrmodeler.core.undolog import Entry


class FlowPolicyTests(unittest.TestCase):
    def test_a_cheap_application_waits_the_minimum_interval(self):
        flow = clay_flow.Flow(0.0)
        self.assertFalse(flow.due(0.05, 1.0, 0.05))
        self.assertTrue(flow.due(clay_flow.INTERVAL, 1.0, 0.05))

    def test_an_expensive_application_spreads_the_next_ones_out(self):
        flow = clay_flow.Flow(0.0)
        flow.record(1.0, 0.3, True, None)
        self.assertAlmostEqual(flow.wait(), clay_flow.LOAD * 0.3)
        self.assertFalse(flow.due(1.5, 1.0, 0.05))
        self.assertTrue(flow.due(1.0 + clay_flow.LOAD * 0.3, 1.0, 0.05))

    def test_a_hand_that_has_not_moved_enough_adds_nothing(self):
        flow = clay_flow.Flow(0.0)
        self.assertFalse(flow.due(5.0, clay_flow.MIN_STEP * 0.05 * 0.9, 0.05))
        self.assertTrue(flow.due(5.0, clay_flow.MIN_STEP * 0.05 * 1.1, 0.05))

    def test_a_refusal_stops_the_flow_but_an_empty_result_does_not(self):
        flow = clay_flow.Flow(0.0)
        for text in clay_flow.BENIGN:
            flow.record(1.0, 0.0, False, text)
            self.assertIsNone(flow.failure)
        self.assertEqual(flow.applied, 0)
        flow.record(2.0, 0.0, False, "Mesh is not closed")
        self.assertEqual(flow.failure, "Mesh is not closed")
        self.assertFalse(flow.due(9.0, 1.0, 0.05))

    def test_a_refusal_without_a_text_still_stops_it(self):
        flow = clay_flow.Flow(0.0)
        flow.record(1.0, 0.0, False, None)
        self.assertEqual(flow.failure, "Clay failed")

    def test_applications_are_counted(self):
        flow = clay_flow.Flow(0.0)
        flow.record(1.0, 0.0, True, None)
        flow.record(2.0, 0.0, True, None)
        self.assertEqual(flow.applied, 2)


class FlowToolTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False

    def hold(self, t, x, trigger=0.9):
        self.step(t, pen(x, trigger=trigger))

    def test_clay_is_laid_at_the_press_before_anything_moves(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.assertEqual(self.scene.stamps, 1)

    def test_frames_closer_than_the_interval_do_not_each_apply_a_chunk(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1.0, 0.0)
        for i in range(1, 6):
            self.hold(1.0 + i * clay_flow.INTERVAL / 10.0, i * radius)
        self.assertEqual(self.scene.stamps, 1)
        self.hold(1.0 + clay_flow.INTERVAL * 1.01, 6 * radius)
        self.assertEqual(self.scene.stamps, 2)

    def test_the_applied_part_leaves_the_preview(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, radius)
        self.assertEqual(len(self.ghost()["points"]), 2)
        self.assertTrue(mathx.distance(self.ghost()["points"][0], self.ghost()["points"][-1]) < 1e-9)

    def test_a_hand_that_stays_still_adds_no_more_clay(self):
        self.step(0, pen(0.0))
        for i in range(1, 8):
            self.hold(i, 0.0)
        self.assertEqual(self.scene.stamps, 1)

    def test_a_refusal_in_the_middle_of_the_stroke_stops_the_flow_and_says_why(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.scene.stamp_result = (False, "Mesh is not closed")
        self.hold(2, radius)
        self.hold(3, 2 * radius)
        self.hold(4, 3 * radius)
        self.assertEqual(self.scene.stamps, 2)
        self.step(5, pen(3 * radius))
        self.assertEqual(self.tools.note, "Mesh is not closed")
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_an_empty_chunk_does_not_stop_the_flow(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.scene.stamp_result = (False, "No change (inside or bad mesh)")
        self.hold(2, radius)
        self.scene.stamp_result = (True, None)
        self.hold(3, 2 * radius)
        self.assertEqual(self.scene.stamps, 3)

    def test_with_keep_uniform_the_whole_stroke_is_one_commit_and_one_remesh(self):
        radius = self.session.sculpt.radius
        self.tools.uniform = True
        self.step(0, pen(0.0))
        for i in range(1, 6):
            self.hold(i, i * radius)
        self.step(7, pen(5 * radius))
        self.assertEqual((self.scene.commits, self.scene.remeshes), (1, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 2))

    def test_the_tail_of_the_stroke_is_laid_when_the_trigger_is_released(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1.0, 0.0)
        self.hold(1.0 + clay_flow.INTERVAL / 4.0, 3 * radius)
        self.assertEqual(self.scene.stamps, 1)
        self.step(1.1 * 1.0 + 0.05, pen(3 * radius))
        self.assertEqual(self.scene.stamps, 2)
        xs = [v[0] for v in self.scene.shapes[1][0]["vertices"]]
        self.assertAlmostEqual(max(xs), 3 * radius + radius, places=6)

    def test_losing_the_hand_keeps_what_was_laid_as_one_undo_entry_without_a_remesh(self):
        self.tools.uniform = True
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, self.session.sculpt.radius)
        self.session.step(fakes.frame(3, right=fakes.Hand()))
        self.assertEqual((self.scene.stamps, self.scene.commits, self.scene.remeshes), (2, 1, 0))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_a_pen_that_never_applies_makes_no_undo_entry_and_no_remesh(self):
        self.tools.uniform = True
        self.scene.stamp_result = (False, "Clay failed")
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.step(2, pen(0.0))
        self.assertEqual((self.scene.commits, self.scene.remeshes), (0, 0))
        self.assertIsNone(self.session.undo_log.last())


class SingleTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False
        self.tools.clay_single = True

    def test_single_places_one_stamp_per_pull_wherever_the_hand_goes(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        for i in range(2, 8):
            self.step(i, pen(i * radius, trigger=0.9))
        self.step(9, pen(9 * radius))
        self.assertEqual(self.scene.stamps, 1)
        self.assertAlmostEqual(max(v[0] for v in self.scene.shapes[0][0]["vertices"]), radius, places=6)
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_single_keeps_showing_only_the_ball_while_the_trigger_is_held(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.1, trigger=0.9))
        item = self.session.view()["shapes"][0]
        self.assertEqual((item["state"], item["points"]), ("ready", []))


class StabilizerTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False
        self.session.sculpt.stabilize = 0.05

    def test_the_clay_trails_the_hand_by_the_rope_length(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.5, trigger=0.9))
        tip = self.session.view()["shapes"][0]["points"][-1]
        self.assertAlmostEqual(tip[0], 0.5 - 0.05, places=6)

    def test_without_the_stabilizer_the_clay_sits_under_the_hand(self):
        self.session.sculpt.stabilize = 0.0
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.5, trigger=0.9))
        tip = self.session.view()["shapes"][0]["points"][-1]
        self.assertAlmostEqual(tip[0], 0.5, places=6)


if __name__ == "__main__":
    unittest.main()
