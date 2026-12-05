import math
import unittest

import fakes
from test_sculpt import pen

from vrmodeler.core import deform_lines, mathx, overlay, sculpt
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry


class SphereBrushTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.surface_z = 0.7
        self.session = Session(self.scene)

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def test_the_sphere_floats_at_the_distance_set_in_the_tool_state(self):
        self.step(0, pen(0.0))
        center = self.session.view()["brushes"][0]["center"]
        self.assertTrue(mathx.distance(center, (0.0, 0.0, 0.7)) < 1e-9)
        self.session.tool_state.brush_distance = 0.5
        self.step(1, pen(0.0))
        brush = self.session.view()["brushes"][0]
        self.assertTrue(mathx.distance(brush["center"], (0.0, 0.0, 0.5)) < 1e-9)
        self.assertEqual(brush["state"], "miss")
        self.scene.surface_z = 0.5
        self.step(2, pen(0.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "ready")

    def test_the_effect_is_the_circle_where_the_sphere_cuts_the_surface(self):
        radius = self.session.sculpt.radius
        for gap in (0.0, 0.2 * radius, 0.6 * radius, 0.95 * radius):
            self.scene.surface_z = 0.7 - gap
            self.scene.dabs.clear()
            self.step(0, pen(0.0, trigger=0.8))
            expected = math.sqrt(radius ** 2 - gap ** 2)
            self.assertAlmostEqual(self.scene.dabs[0][2], expected)
            self.assertTrue(mathx.distance(self.scene.dabs[0][0][-1], (0.0, 0.0, 0.7 - gap)) < 1e-9)
            self.step(1, pen(0.0))

    def test_a_sphere_that_does_not_reach_the_surface_does_nothing(self):
        self.scene.surface_z = 0.7 - self.session.sculpt.radius
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "active")
        self.assertEqual(self.scene.dabs, [])
        self.step(1, pen(0.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "miss")
        self.assertIsNone(self.session.undo_log.last())

    def test_a_kiss_thinner_than_the_smallest_brush_does_nothing(self):
        radius = self.session.sculpt.radius
        self.scene.surface_z = 0.7 - math.sqrt(radius ** 2 - (sculpt.MIN_RADIUS * 0.5) ** 2)
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.scene.dabs, [])

    def test_the_stroke_starts_dabbing_when_the_sphere_reaches_the_surface(self):
        self.scene.surface_z = None
        self.step(0, pen(0.0, trigger=1.0))
        self.step(1, pen(0.1, trigger=1.0))
        self.assertEqual(self.scene.dabs, [])
        self.scene.surface_z = 0.7
        self.step(2, pen(0.2, trigger=1.0))
        self.assertEqual(len(self.scene.dabs), 1)
        self.assertTrue(mathx.distance(self.scene.dabs[0][0][-1], (0.2, 0.0, 0.7)) < 1e-9)
        self.step(3, pen(0.2))
        self.assertEqual(self.session.undo_log.last(), Entry("stroke", 1))

    def test_a_stroke_that_leaves_the_surface_stops_dabbing_and_resumes(self):
        self.step(0, pen(0.0, trigger=1.0))
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.scene.surface_z = None
        self.step(1, pen(spacing * 3.0, trigger=1.0))
        self.scene.surface_z = 0.7
        self.step(2, pen(spacing * 6.0, trigger=1.0))
        self.assertEqual(len(self.scene.dabs), 2)

    def test_the_dab_spacing_follows_the_size_of_the_footprint(self):
        radius = self.session.sculpt.radius
        self.scene.surface_z = 0.7 - 0.8 * radius
        footprint = 0.6 * radius
        self.step(0, pen(0.0, trigger=1.0))
        self.step(1, pen(sculpt.SPACING * footprint * 0.9, trigger=1.0))
        self.assertEqual(len(self.scene.dabs), 1)
        self.step(2, pen(sculpt.SPACING * footprint * 1.1, trigger=1.0))
        self.assertEqual(len(self.scene.dabs), 2)

    def test_the_eye_looks_at_the_dab_along_the_surface_normal(self):
        self.scene.surface_normal = (1.0, 0.0, 0.0)
        self.step(0, pen(0.0, trigger=1.0))
        eye = self.scene.dabs[0][3]
        self.assertTrue(mathx.distance(eye, (0.2, 0.0, 0.7)) < 1e-9)

    def test_the_eye_keeps_a_distance_proportional_to_a_large_footprint(self):
        self.session.sculpt.radius = 0.2
        self.step(0, pen(0.0, trigger=1.0))
        eye = self.scene.dabs[0][3]
        self.assertAlmostEqual(eye[2] - 0.7, 0.6)

    def test_the_sphere_is_drawn_even_when_it_touches_nothing(self):
        self.scene.surface_z = None
        self.step(0, pen(0.0))
        brush = self.session.view()["brushes"][0]
        self.assertEqual(brush["state"], "miss")
        self.assertTrue(mathx.distance(brush["center"], (0.0, 0.0, 0.7)) < 1e-9)
        self.assertTrue(mathx.distance(brush["normal"], (0.0, 0.0, 1.0)) < 1e-9)
        ball = self.session.view()["balls"][0]
        self.assertEqual((ball["side"], ball["state"]), ("right", "miss"))
        self.assertTrue(mathx.distance(ball["center"], (0.0, 0.0, 0.7)) < 1e-9)
        self.assertAlmostEqual(ball["radius"], self.session.sculpt.world_radius())

    def test_the_ball_follows_the_state_of_the_stroke(self):
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["balls"][0]["state"], "ready")
        self.step(1, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.view()["balls"][0]["state"], "active")

    def test_no_ball_outside_sculpt_mode(self):
        self.scene.sculpt_object = None
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["balls"], [])

    def test_the_ball_is_drawn_with_its_circles_in_the_colour_of_its_state(self):
        self.step(0, pen(0.0))
        colors = [c[0] for c in overlay.segments(self.session.view())]
        self.assertIn(deform_lines.COLORS["ready"], colors)
        self.step(1, pen(0.0, trigger=1.0))
        colors = [c[0] for c in overlay.segments(self.session.view())]
        self.assertIn(deform_lines.COLORS["active"], colors)
        self.assertNotIn(deform_lines.COLORS["ready"], colors)

    def test_the_cut_line_exists_only_while_the_sphere_touches_the_object(self):
        self.step(0, pen(0.0))
        rings = overlay.brush_rings(self.session.view())
        self.assertEqual(len(rings), 1)
        self.assertTrue(mathx.distance(rings[0]["center"], (0.0, 0.0, 0.7)) < 1e-9)
        self.assertAlmostEqual(rings[0]["radius"], self.session.sculpt.world_radius())
        self.scene.surface_z = None
        self.step(1, pen(0.0))
        self.assertEqual(overlay.brush_rings(self.session.view()), [])
        self.assertIn(deform_lines.COLORS["miss"], [c[0] for c in overlay.segments(self.session.view())])

    def test_a_ring_around_a_floating_centre_is_still_given_with_the_full_radius(self):
        self.scene.surface_z = 0.7 - 0.8 * self.session.sculpt.radius
        self.step(0, pen(0.0))
        ring = overlay.brush_rings(self.session.view())[0]
        self.assertTrue(mathx.distance(ring["center"], (0.0, 0.0, 0.7)) < 1e-9)
        self.assertAlmostEqual(ring["radius"], self.session.sculpt.radius)


if __name__ == "__main__":
    unittest.main()
