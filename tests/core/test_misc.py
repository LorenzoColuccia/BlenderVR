import unittest

import fakes
from vrmodeler.core import actionspec, mathx
from vrmodeler.core.inputs import BUTTONS
from vrmodeler.core.perf import FrameStats, percentile
from vrmodeler.core.simhand import MAX_DEPTH, MIN_DEPTH, SimState, hand_on_ray


class ActionSpecTests(unittest.TestCase):
    def test_spec_is_consistent(self):
        self.assertEqual(actionspec.problems(), [])

    def test_undo_and_redo_go_through_blender_actions(self):
        ops = {a.name: a.op for a in actionspec.ACTIONS if a.op}
        self.assertEqual(ops, {"a": "vrmodeler.shortcut", "b": "vrmodeler.shortcut",
                               "stick_click": "vrmodeler.shortcut"})

    def test_buttons_have_actions(self):
        for button in BUTTONS:
            self.assertIn(button, actionspec.float_actions())


class PerfTests(unittest.TestCase):
    def test_summary(self):
        stats = FrameStats(budget=0.002)
        for i in range(10):
            stats.add(i * 0.01, 0.003 if i == 4 else 0.001)
        s = stats.summary()
        self.assertAlmostEqual(s["fps"], 100.0)
        self.assertAlmostEqual(s["work_ms_max"], 3.0)
        self.assertEqual(s["over_budget"], 1)
        self.assertEqual(s["frames"], 10)

    def test_empty_and_percentile(self):
        self.assertEqual(FrameStats().summary()["fps"], 0.0)
        self.assertEqual(percentile([], 0.5), 0.0)
        self.assertEqual(percentile([3, 1, 2], 1.0), 3)


class SimTests(unittest.TestCase):
    def test_hand_on_ray(self):
        loc, rot = hand_on_ray((0, 0, 0), (2, 0, 0), 0.5)
        self.assertEqual(loc, (0.5, 0.0, 0.0))
        forward = mathx.pose_forward((loc, rot))
        self.assertTrue(mathx.distance(forward, (1, 0, 0)) < 1e-9)

    def test_state(self):
        sim = SimState()
        sim.change_depth(1000.0)
        self.assertEqual(sim.depth, MAX_DEPTH)
        sim.change_depth(0.0)
        self.assertEqual(sim.depth, MIN_DEPTH)
        sim.set_button("squeeze", True)
        self.assertEqual(sim.frame.right.squeeze, 1.0)
        sim.switch_hand()
        self.assertTrue(sim.frame.left.active)
        sim.point(mathx.IDENTITY_POSE, (0, 0, 0), (0, 1, 0), (0, 0, 1))
        self.assertTrue(mathx.distance(sim.frame.left.grip[0], (0, MIN_DEPTH, 0)) < 1e-9)
        snap = sim.snapshot(4.0)
        sim.set_button("trigger", True)
        self.assertEqual(snap.left.trigger, 0.0)
        with self.assertRaises(ValueError):
            sim.set_button("stick", True)
        self.assertIs(fakes.FakeScene().nearest((0, 0, 0), 1.0), None)


if __name__ == "__main__":
    unittest.main()
