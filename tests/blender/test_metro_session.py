import unittest

import bl
from shapekit import sculpt_target

from vrmodeler.blender import runtime, shape_ops
from vrmodeler.blender.sources import SimSource
from vrmodeler.core import mathx, metro_spec, toolstate

HEAD = (mathx.ORIGIN, mathx.IDENTITY_Q)
DEPTH = -1.4


class MetroSessionTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()
        bl.register()
        self.source = SimSource()
        self.current = runtime.start(self.source, record=False)
        self.session = self.current.session
        self.session.tool_state.choose(toolstate.METRO)

    def tearDown(self):
        runtime.stop("test done")
        bl.unregister()
        shape_ops.sweep()

    def frame(self, x, z, pressed):
        self.source.sim.point(HEAD, (x, DEPTH, z), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        self.source.sim.set_button("trigger", pressed)
        self.assertIsNotNone(self.current.tick())

    def measure(self, start, end):
        self.frame(*start, False)
        self.frame(*start, True)
        self.frame(*end, True)
        self.frame(*end, False)

    def test_the_points_land_on_the_real_surface_and_the_length_is_the_chord(self):
        self.measure((-0.2, 0.0), (0.2, 0.0))
        self.assertEqual(self.session.errors, 0)
        rulers = self.session.tool_state.rulers
        self.assertEqual(len(rulers), 1)
        for point in (rulers[0]["a"], rulers[0]["b"]):
            self.assertAlmostEqual(mathx.length(point), 0.5, delta=0.01)
        self.assertAlmostEqual(mathx.distance(rulers[0]["a"], rulers[0]["b"]), 0.4, delta=0.01)
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.session.sculpt.total_dabs, 0)

    def test_the_label_text_is_in_centimetres(self):
        self.measure((-0.2, 0.0), (0.2, 0.0))
        text = self.session.view()["tags"][0]["text"]
        self.assertTrue(text.endswith(" cm"))
        self.assertAlmostEqual(float(text[:-3]), 40.0, delta=1.0)

    def test_a_ray_that_misses_the_object_measures_in_the_air(self):
        self.measure((2.0, 0.0), (2.2, 0.0))
        rulers = self.session.tool_state.rulers
        self.assertEqual(len(rulers), 1)
        origin = self.session.last_frame.hand("right").aim[0]
        reach = metro_spec.FREE_REACH * self.session.metro.scale
        self.assertAlmostEqual(mathx.distance(origin, rulers[0]["b"]), reach, places=4)
        self.assertAlmostEqual(mathx.distance(rulers[0]["a"], rulers[0]["b"]), 0.2, places=4)

    def test_the_tips_say_surface_or_free(self):
        self.frame(0.0, 0.0, False)
        self.assertEqual([t["state"] for t in self.session.view()["tips"]], ["surface"])
        self.frame(2.0, 0.0, False)
        self.assertEqual([t["state"] for t in self.session.view()["tips"]], ["free"])


if __name__ == "__main__":
    unittest.main()
