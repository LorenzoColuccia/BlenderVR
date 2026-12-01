import math
import unittest

import fakes
from vrmodeler.core import mathx, sculpt
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import UndoLog

DOWN = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def pen(x, trigger=0.0, stick=(0.0, 0.0), rot=DOWN):
    return fakes.hand_at((x, 0.0, 1.0), rot=rot, trigger=trigger, stick=stick)


class UndoLogTests(unittest.TestCase):
    def test_push_undo_redo(self):
        log = UndoLog()
        self.assertEqual(log.undo_steps(), 1)
        log.push("step", 1)
        log.push("stroke", 12)
        log.push("stroke", 0)
        self.assertEqual(log.undo_steps(), 12)
        self.assertEqual(log.undo_steps(), 1)
        self.assertEqual(log.redo_steps(), 1)
        self.assertEqual(log.redo_steps(), 12)
        self.assertEqual(log.redo_steps(), 1)
        log.undo_steps()
        log.push("step", 1)
        self.assertEqual(log.undone, [])

    def test_limit(self):
        log = UndoLog(limit=3)
        for i in range(5):
            log.push("step", i + 1)
        self.assertEqual([e[1] for e in log.done], [3, 4, 5])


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
        self.assertEqual(self.session.view()["brushes"][0][2], "ready")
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
        self.assertTrue(mathx.distance(points[1], (spacing * 1.5, 0.0, 0.5)) < 1e-9)
        self.assertAlmostEqual(pressure, 0.9)
        self.assertAlmostEqual(radius, self.session.sculpt.radius)
        self.step(4, pen(spacing * 1.5))
        self.assertEqual(self.scene.sculpt_calls, ["begin", "end"])
        self.assertEqual(self.session.undo_log.last(), ("stroke", 2))
        self.assertEqual(self.notes, [("stroke", {"hand": "right", "dabs": 2, "failed": 0})])
        self.assertEqual(self.scene.selection, [])
        self.step(5, pen(0.0))
        self.assertTrue(mathx.distance(self.session.view()["brushes"][0][0], (0.0, 0.0, -4.0)) < 1e-9)

    def test_miss_shows_default_reach(self):
        self.scene.hit_distance = None
        self.step(0, pen(0.0))
        center, _, state = self.session.view()["brushes"][0]
        self.assertEqual(state, "miss")
        self.assertTrue(mathx.distance(center, (0.0, 0.0, 1.0 - sculpt.DEFAULT_REACH)) < 1e-9)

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

    def test_grip_grabs_world_not_object_in_sculpt_mode(self):
        nav = fakes.FakeNavigator()
        session = Session(self.scene, navigator=nav)
        hand = fakes.hand_at((0.0, 0.0, 0.5), squeeze=1.0)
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
        self.assertEqual(self.session.view()["brushes"][0][2], "active")

    def test_commands_add_undo_steps(self):
        self.scene.sculpt_object = None
        self.step(0, pen(0.0, trigger=1.0))
        self.assertEqual(self.session.undo_log.last(), ("step", 1))


if __name__ == "__main__":
    unittest.main()
