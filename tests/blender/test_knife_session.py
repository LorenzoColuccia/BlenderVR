import unittest

import bl
from bl import bpy
from shapekit import sculpt_target, volume

from vrmodeler.blender import runtime, shape_ops
from vrmodeler.blender.sources import SimSource
from vrmodeler.core import mathx, toolstate

HEAD = (mathx.ORIGIN, mathx.IDENTITY_Q)
DEPTH = -1.4


class KnifeSessionTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()
        self.whole = volume(self.obj)
        bl.register()
        self.source = SimSource()
        self.current = runtime.start(self.source, record=False)
        self.session = self.current.session
        self.session.tool_state.choose(toolstate.KNIFE)

    def tearDown(self):
        runtime.stop("test done")
        bl.unregister()
        shape_ops.sweep()

    def frame(self, x, z, pressed):
        self.source.sim.point(HEAD, (x, DEPTH, z), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        self.source.sim.set_button("trigger", pressed)
        self.assertIsNotNone(self.current.tick())

    def draw(self, x, low=-0.6, high=0.6, count=24):
        self.frame(x, low, False)
        for i in range(count + 1):
            self.frame(x, low + (high - low) * i / count, True)
        self.frame(x, high, False)

    def test_a_vertical_stroke_cuts_the_sculpt_target_in_two_with_one_undo_entry(self):
        self.draw(0.1)
        self.assertEqual(self.session.errors, 0)
        names = sorted(o.name for o in bpy.data.objects if o.type == "MESH")
        self.assertEqual(names, ["Clay", "Clay.001"])
        piece = bpy.data.objects["Clay.001"]
        self.assertAlmostEqual((volume(self.obj) + volume(piece)) / self.whole, 1.0, delta=0.002)
        self.assertEqual(self.obj.mode, "SCULPT")
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("knife", 1))
        self.assertEqual(self.session.history("undo"), ("blender", 1))
        self.assertEqual((self.session.knife.cuts, self.session.knife.failed), (1, 0))
        self.assertEqual(self.session.tool_state.note, "Cut in two: Clay + Clay.001")
        self.assertEqual(self.session.sculpt.total_dabs, 0)

    def test_a_stroke_beside_the_object_says_the_beam_misses_it(self):
        self.draw(3.0)
        self.assertEqual(self.session.tool_state.note, "The beam does not cross the object")
        self.assertEqual(sorted(o.name for o in bpy.data.objects if o.type == "MESH"), ["Clay"])
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual((self.session.knife.cuts, self.session.knife.failed), (0, 1))

    def test_the_preview_shows_the_curve_and_the_beam_while_drawing(self):
        self.frame(0.1, -0.6, False)
        for i in range(10):
            self.frame(0.1, -0.6 + 0.1 * i, True)
        item = self.session.view()["knives"][0]
        self.assertEqual(item["state"], "active")
        self.assertAlmostEqual(abs(item["normal"][1]), 1.0, places=4)


if __name__ == "__main__":
    unittest.main()
