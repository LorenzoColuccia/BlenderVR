import math
import unittest

import fakes
from vrmodeler.core import brushes, mathx, sculpt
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
        self.scene.hit_distance = 0.5
        self.notes = []
        self.session = Session(self.scene)
        self.session.sculpt.note = lambda kind, data: self.notes.append((kind, data))

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def test_stroke_on_the_ray_hit_with_spacing_and_one_undo_entry(self):
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "ready")
        self.step(1, pen(0.0, trigger=0.8))
        self.assertEqual(self.scene.sculpt_calls, ["begin"])
        points, _, _, origin = self.scene.dabs[0]
        self.assertTrue(mathx.distance(points[-1], (0.0, 0.0, 0.5)) < 1e-9)
        self.assertEqual(origin, (0.0, 0.0, 1.0))
        self.scene.hit_distance = 5.0
        self.step(2, pen(spacing * 0.5, trigger=0.8))
        self.assertEqual(len(self.scene.dabs), 1)
        self.step(3, pen(spacing * 1.5, trigger=0.9))
        self.assertEqual(len(self.scene.dabs), 2)
        points, pressure, radius, _ = self.scene.dabs[1]
        self.assertEqual(len(points), 1)
        self.assertTrue(mathx.distance(points[0], (spacing * 1.5, 0.0, 0.5)) < 1e-9)
        self.assertAlmostEqual(pressure, 0.9)
        self.assertAlmostEqual(radius, self.session.sculpt.radius)
        self.step(4, pen(spacing * 1.5))
        self.assertEqual(self.scene.sculpt_calls, ["begin", "end"])
        self.assertEqual(self.session.undo_log.last(), Entry("stroke", 2))
        self.assertEqual(self.notes, [("stroke", {"hand": "right", "dabs": 2, "failed": 0})])
        self.assertEqual(self.scene.selection, [])
        self.step(5, pen(0.0))
        self.assertTrue(mathx.distance(self.session.view()["brushes"][0]["center"], (0.0, 0.0, -4.0)) < 1e-9)

    def test_the_anchor_is_the_last_surface_point_aimed_at_and_survives_a_miss(self):
        self.assertIsNone(self.session.sculpt.anchor)
        self.step(0, pen(0.3))
        self.assertTrue(mathx.distance(self.session.sculpt.anchor, (0.3, 0.0, 0.5)) < 1e-9)
        self.scene.hit_distance = None
        self.step(1, pen(0.6))
        self.assertTrue(mathx.distance(self.session.sculpt.anchor, (0.3, 0.0, 0.5)) < 1e-9)

    def test_the_anchor_follows_the_stroke_and_ignores_a_hand_busy_with_the_panel(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.8))
        self.scene.hit_distance = 5.0
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.step(2, pen(spacing * 2.0, trigger=0.8))
        self.assertTrue(mathx.distance(self.session.sculpt.anchor,
                                       (spacing * 2.0, 0.0, 0.5)) < 1e-9)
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
        self.assertTrue(near(first, [(0.0, 0.0, 0.5)] * 2))
        self.assertTrue(near(second, [(0.0, 0.0, 0.5), (spacing * 1.5, 0.0, 0.5)]))

    def test_clay_thumb_builds_up_on_the_previous_point(self):
        self.scene.brush_kind = "CLAY_THUMB"
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(spacing * 1.5, trigger=0.8))
        points = self.scene.dabs[1][0]
        self.assertTrue(near(points[:-1], [(0.0, 0.0, 0.5)] * (brushes.buildup_steps(1) + 1)))

    def test_miss_shows_default_reach(self):
        self.scene.hit_distance = None
        self.step(0, pen(0.0))
        brush = self.session.view()["brushes"][0]
        self.assertEqual(brush["state"], "miss")
        self.assertTrue(mathx.distance(brush["center"], (0.0, 0.0, 1.0 - sculpt.DEFAULT_REACH)) < 1e-9)
        self.assertTrue(mathx.distance(brush["normal"], (0.0, 0.0, 1.0)) < 1e-9)

    def test_brush_normal_follows_surface_and_is_kept_while_stroking(self):
        self.scene.hit_normal = (1.0, 0.0, 0.0)
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["brushes"][0]["normal"], (1.0, 0.0, 0.0))
        self.step(1, pen(0.0, trigger=1.0))
        self.scene.hit_normal = (0.0, 1.0, 0.0)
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

    def test_radius_follows_world_scale(self):
        f = fakes.frame(0, right=pen(0.0, trigger=1.0))
        f.nav = ((0.0, 0.0, 0.0), mathx.IDENTITY_Q, 3.0)
        self.session.step(f)
        self.assertAlmostEqual(self.scene.dabs[0][2], self.session.sculpt.radius * 3.0)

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
        self.assertEqual(self.session.sculpt.view(), {"brushes": [], "sculpt": None})

    def test_active_brush_state(self):
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.view()["brushes"][0]["state"], "active")

    def test_commands_add_undo_steps(self):
        self.scene.sculpt_object = None
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.undo_log.last(), Entry("step", 1))


if __name__ == "__main__":
    unittest.main()
