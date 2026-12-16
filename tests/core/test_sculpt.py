import math
import unittest

import fakes

from vrmodeler.core import brushes, mathx, sculpt, sphere_touch
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry

DOWN = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def pen(x, trigger=0.0, stick=(0.0, 0.0), rot=DOWN):
    return fakes.hand_at((x, 0.0, 1.0), rot=rot, trigger=trigger, stick=stick)


def near(points, expected):
    return len(points) == len(expected) and all(
        mathx.distance(a, b) < 1e-9 for a, b in zip(points, expected))


class SculptToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.surface_z = 0.7
        self.notes = []
        self.session = Session(self.scene)
        self.session.sculpt.note = lambda kind, data: self.notes.append((kind, data))

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def test_stroke_on_the_sphere_contact_with_spacing_and_one_undo_entry(self):
        radius = self.session.sculpt.radius
        spacing = sculpt.SPACING * radius
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "ready")
        self.step(1, pen(0.0, trigger=0.8))
        self.assertEqual(self.scene.sculpt_calls, ["begin"])
        points, _, size, eye = self.scene.dabs[0]
        self.assertTrue(mathx.distance(points[-1], (0.0, 0.0, 0.7)) < 1e-9)
        self.assertAlmostEqual(size, radius)
        self.assertTrue(mathx.distance(eye, (0.0, 0.0, 0.7 + sphere_touch.EYE_MIN)) < 1e-9)
        self.step(2, pen(spacing * 0.5, trigger=0.8))
        self.assertEqual(len(self.scene.dabs), 1)
        self.step(3, pen(spacing * 1.5, trigger=0.9))
        self.assertEqual(len(self.scene.dabs), 2)
        points, pressure, size, _ = self.scene.dabs[1]
        self.assertEqual(len(points), 1)
        self.assertTrue(mathx.distance(points[0], (spacing * 1.5, 0.0, 0.7)) < 1e-9)
        self.assertAlmostEqual(pressure, 0.9)
        self.assertAlmostEqual(size, radius)
        self.step(4, pen(spacing * 1.5))
        self.assertEqual(self.scene.sculpt_calls, ["begin", "end"])
        self.assertEqual(self.session.undo_log.last(), Entry("stroke", 2))
        self.assertEqual(self.notes, [("stroke", {"hand": "right", "dabs": 2, "failed": 0})])
        self.assertEqual(self.scene.selection, [])

    def test_the_anchor_is_the_last_surface_point_touched_and_survives_a_miss(self):
        self.assertIsNone(self.session.sculpt.anchor)
        self.step(0, pen(0.3))
        self.assertTrue(mathx.distance(self.session.sculpt.anchor, (0.3, 0.0, 0.7)) < 1e-9)
        self.scene.surface_z = None
        self.step(1, pen(0.6))
        self.assertTrue(mathx.distance(self.session.sculpt.anchor, (0.3, 0.0, 0.7)) < 1e-9)

    def test_the_anchor_follows_the_stroke_and_ignores_a_hand_busy_with_the_panel(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.8))
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.step(2, pen(spacing * 2.0, trigger=0.8))
        self.assertTrue(mathx.distance(self.session.sculpt.anchor,
                                       (spacing * 2.0, 0.0, 0.7)) < 1e-9)
        self.step(3, pen(spacing * 2.0))
        kept = self.session.sculpt.anchor
        self.session.sculpt.busy = lambda side: True
        self.step(4, pen(0.9))
        self.assertEqual(self.session.sculpt.anchor, kept)

    def test_direction_brush_gets_previous_point(self):
        self.scene.brush_kind = "CLAY_STRIPS"
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(spacing * 1.5, trigger=0.8))
        first, second = self.scene.dabs[0][0], self.scene.dabs[1][0]
        self.assertTrue(near(first, [(0.0, 0.0, 0.7)] * 2))
        self.assertTrue(near(second, [(0.0, 0.0, 0.7), (spacing * 1.5, 0.0, 0.7)]))

    def test_clay_thumb_builds_up_on_the_previous_point(self):
        self.scene.brush_kind = "CLAY_THUMB"
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(spacing * 1.5, trigger=0.8))
        points = self.scene.dabs[1][0]
        self.assertTrue(near(points[:-1], [(0.0, 0.0, 0.7)] * (brushes.buildup_steps(1) + 1)))

    def test_brush_normal_follows_surface_and_is_kept_while_stroking(self):
        self.scene.surface_normal = (1.0, 0.0, 0.0)
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["brushes"][0]["normal"], (1.0, 0.0, 0.0))
        self.step(1, pen(0.0, trigger=1.0))
        self.scene.surface_normal = (0.0, 1.0, 0.0)
        self.step(2, pen(0.1, trigger=1.0))
        self.assertEqual(self.session.view()["brushes"][0]["normal"], (1.0, 0.0, 0.0))
        self.step(3, pen(0.1))
        self.step(4, pen(0.1))
        self.assertEqual(self.session.view()["brushes"][0]["normal"], (0.0, 1.0, 0.0))

    def test_failed_dabs_are_not_undo_steps(self):
        self.scene.dab_ok = False
        self.step(0, pen(0.0, trigger=1.0))
        self.step(1, pen(0.0))
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.session.sculpt.view()["sculpt"]["failed"], 1)

    def test_right_stick_changes_radius(self):
        start = self.session.sculpt.radius
        self.step(0, pen(0.0, stick=(0.0, 1.0)))
        self.step(1.0, pen(0.0, stick=(0.0, 1.0)))
        self.assertAlmostEqual(self.session.sculpt.radius, start * math.exp(sculpt.RADIUS_RATE))
        for t in range(2, 40):
            self.step(t, pen(0.0, stick=(0.0, -1.0)))
        self.assertEqual(self.session.sculpt.radius, sculpt.MIN_RADIUS)

    def test_radius_and_distance_follow_world_scale(self):
        self.scene.surface_z = 1.0 - 0.3 * 3.0
        f = fakes.frame(0, right=pen(0.0, trigger=1.0))
        f.nav = ((0.0, 0.0, 0.0), mathx.IDENTITY_Q, 3.0)
        self.session.step(f)
        self.assertAlmostEqual(self.scene.dabs[0][2], self.session.sculpt.radius * 3.0)
        self.assertTrue(mathx.distance(self.scene.dabs[0][0][-1], (0.0, 0.0, 0.1)) < 1e-9)

    def test_no_sculpt_outside_sculpt_mode(self):
        self.scene.sculpt_object = None
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.scene.dabs, [])
        self.assertEqual(self.scene.selection, ["Blob"])

    def test_grip_far_from_object_grabs_world_in_sculpt_mode(self):
        nav = fakes.FakeNavigator()
        session = Session(self.scene, navigator=nav)
        hand = fakes.hand_at((0.0, 0.0, 3.0), squeeze=1.0)
        session.step(fakes.frame(0, right=hand))
        self.assertEqual(session.grab.view()["held"], {})
        self.assertIn("right", session.navigation.anchors)

    def test_leaving_sculpt_mode_ends_stroke(self):
        self.step(0, pen(0.0, trigger=1.0))
        self.scene.sculpt_object = None
        self.step(1, pen(0.1, trigger=1.0))
        self.assertEqual(self.scene.sculpt_calls, ["begin", "end"])
        self.assertEqual(self.session.sculpt.view(), {"brushes": [], "balls": [], "sculpt": None})

    def test_active_brush_state(self):
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "active")

    def test_commands_add_undo_steps(self):
        self.scene.sculpt_object = None
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.undo_log.last(), Entry("step", 1))


if __name__ == "__main__":
    unittest.main()
