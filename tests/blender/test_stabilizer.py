import os
import tempfile
import unittest

import bl
from shapekit import sculpt_target

from vrmodeler.blender import paths, runtime
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.blender.sources import SimSource
from vrmodeler.core import mathx
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import BRUSH

HEAD = (mathx.ORIGIN, mathx.IDENTITY_Q)
DEPTH = -1.4


class StabilizerPreferencesTests(unittest.TestCase):
    def test_the_length_survives_a_new_session_through_the_real_preferences_file(self):
        bl.reset_scene()
        saved = paths.user_file
        with tempfile.TemporaryDirectory() as folder:
            paths.user_file = lambda name: os.path.join(folder, name)
            try:
                first = Session(BlenderScene())
                self.assertEqual(first.sculpt.stabilize, 0.0)
                first.prefs.stabilizer = first.sculpt.stabilize = 0.03
                first.prefs.save()
                self.assertEqual(Session(BlenderScene()).sculpt.stabilize, 0.03)
                BlenderScene().save_preferences({"stabilizer": "a lot"})
                self.assertEqual(Session(BlenderScene()).sculpt.stabilize, 0.0)
            finally:
                paths.user_file = saved


class StabilizedStrokeInBlenderTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()
        bl.register()
        self.source = SimSource()
        self.current = runtime.start(self.source, record=False)
        self.session = self.current.session
        self.session.sculpt.stabilize = 0.02
        self.session.tool_state.choose(BRUSH)

    def tearDown(self):
        runtime.stop("test done")
        bl.unregister()

    def frame(self, x, pressed):
        self.source.sim.point(HEAD, (x, DEPTH, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        self.source.sim.set_button("trigger", pressed)
        self.assertIsNotNone(self.current.tick())

    def stroke(self, brush):
        self.assertTrue(self.current.session.scene.set_brush(brush))
        kind = self.current.session.scene.sculpt_brush()
        self.frame(0.0, False)
        self.frame(0.0, True)
        self.frame(0.1, True)
        started = self.session.sculpt.strokes["right"]
        pull = self.session.view()["brushes"][0].get("pull")
        center = self.session.view()["brushes"][0]["center"]
        self.frame(0.1, False)
        return kind, started, pull, center

    def test_a_drawing_brush_gets_the_rope_and_the_tip_trails_the_hand(self):
        kind, stroke, pull, center = self.stroke("Draw")
        self.assertEqual(kind, "DRAW")
        self.assertIsNotNone(stroke.rope)
        self.assertAlmostEqual(mathx.distance(pull, center), 0.02, places=6)
        self.assertEqual(self.session.errors, 0)

    def test_a_brush_that_drags_the_surface_keeps_following_the_hand(self):
        kind, stroke, pull, _ = self.stroke("Grab")
        self.assertEqual(kind, "GRAB")
        self.assertIsNone(stroke.rope)
        self.assertIsNone(pull)
        self.assertEqual(self.session.errors, 0)

    def test_no_length_means_no_rope_with_the_real_brushes(self):
        self.session.sculpt.stabilize = 0.0
        _, stroke, pull, _ = self.stroke("Draw")
        self.assertIsNone(stroke.rope)
        self.assertIsNone(pull)


if __name__ == "__main__":
    unittest.main()
