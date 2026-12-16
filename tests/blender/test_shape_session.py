import unittest
from unittest import mock

import bl
from shapekit import BALL, counts, sculpt_target, volume

from vrmodeler.blender import runtime, shape_ops
from vrmodeler.blender.sources import SimSource
from vrmodeler.core import mathx, toolstate

HEAD = (mathx.ORIGIN, mathx.IDENTITY_Q)
DEPTH = -1.4
RADIUS = 0.05


class ShapeSessionTests(unittest.TestCase):
    def setUp(self):
        self.pushes = mock.patch("vrmodeler.blender.steps.push", return_value=True)
        self.pushes.start()
        self.obj = sculpt_target()
        bl.register()
        self.source = SimSource()
        self.current = runtime.start(self.source, record=False)
        self.session = self.current.session
        self.session.tool_state.choose(toolstate.SHAPE)
        self.session.tool_state.uniform = False

    def tearDown(self):
        runtime.stop("test done")
        bl.unregister()
        shape_ops.sweep()
        self.pushes.stop()

    def frame(self, x, z, pressed):
        origin = (x, DEPTH, z)
        self.source.sim.point(HEAD, origin, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        self.source.sim.set_button("trigger", pressed)
        self.assertIsNotNone(self.current.tick())

    def test_a_short_pull_places_a_ball_in_front_of_the_hand_and_logs_one_undo_entry(self):
        before, start = volume(self.obj), counts(self.obj)
        for pressed in (False, True, False):
            self.frame(0.0, 0.0, pressed)
        self.assertEqual(self.session.errors, 0)
        self.assertNotEqual(counts(self.obj), start)
        gained = (volume(self.obj) - before) / (BALL * (RADIUS / 0.1) ** 3)
        self.assertTrue(0.3 < gained < 0.7, gained)
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))
        self.assertEqual(self.session.sculpt.total_dabs, 0)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))
        self.assertEqual(self.session.history("undo"), ("blender", 1))

    def test_a_held_stroke_with_the_mirror_on_is_one_entry_of_one_step(self):
        self.obj.data.use_mirror_x = True
        start = counts(self.obj)
        self.frame(0.04, -0.2, False)
        self.frame(0.04, -0.2, True)
        for z in (-0.1, 0.0, 0.1, 0.2):
            self.frame(0.04, z, True)
        self.frame(0.04, 0.2, False)
        self.assertEqual(self.session.errors, 0)
        self.assertNotEqual(counts(self.obj), start)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))
        self.assertEqual(self.session.history("undo"), ("blender", 1))
        xs = [v.co.x for v in self.obj.data.vertices]
        self.assertAlmostEqual(max(xs), -min(xs), places=4)

    def test_a_subtract_pull_digs_and_a_refused_one_says_why(self):
        self.session.tool_state.sign = toolstate.SHAPE_SIGNS[1]
        before = volume(self.obj)
        for pressed in (False, True, False):
            self.frame(0.0, 0.0, pressed)
        self.assertLess(volume(self.obj), before)
        self.obj.shape_key_add(name="Basis")
        for pressed in (True, False):
            self.frame(0.0, 0.0, pressed)
        self.assertEqual(self.session.tool_state.note, "Shape keys are not supported")
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 1))
        self.assertEqual(self.session.undo_log.last().steps, 1)


if __name__ == "__main__":
    unittest.main()
