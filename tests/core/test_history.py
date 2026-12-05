import math
import unittest

import fakes
from vrmodeler.core import brushes, mathx
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry, UndoLog

TURN = mathx.q_from_axis_angle((0, 0, 1), math.pi / 2)


class BrushPointTests(unittest.TestCase):
    def test_points_by_kind(self):
        a, b = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)
        self.assertEqual(brushes.points("DRAW", a, b, 4), [b])
        self.assertEqual(brushes.points("GRAB", a, b, 4), [a, b])
        self.assertEqual(brushes.points("PLANE", a, b, 0), [a, b])
        self.assertEqual(brushes.points("TOPOLOGY", a, b, 0), [a, b])
        self.assertEqual(brushes.points("", a, b, 0), [b])
        thumb = brushes.points("CLAY_THUMB", a, b, 0)
        self.assertEqual(thumb, [a] * (brushes.BUILDUP_STEPS + 1) + [b])

    def test_buildup_grows_and_stops(self):
        steps = [brushes.buildup_steps(i) for i in range(20)]
        self.assertEqual(steps[0], brushes.BUILDUP_STEPS)
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(steps[-1], brushes.BUILDUP_MAX_STEPS)


class UndoLogTests(unittest.TestCase):
    def test_push_undo_redo(self):
        log = UndoLog()
        self.assertIsNone(log.undo())
        log.push("step", 1)
        log.push("stroke", 12)
        log.push("stroke", 0)
        self.assertEqual(log.plan("undo"), ("blender", 12))
        self.assertEqual(log.plan("undo"), ("blender", 1))
        self.assertEqual(log.plan("undo"), ("blender", 1))
        self.assertEqual(log.plan("redo"), ("blender", 1))
        self.assertEqual(log.redo(), Entry("stroke", 12))
        self.assertIsNone(log.redo())
        log.undo()
        log.push("step", 1)
        self.assertEqual(log.undone, [])

    def test_transforms_entry(self):
        log = UndoLog()
        before = [["Cube", [0, 0, 0], [1, 0, 0, 0], [1, 1, 1]]]
        after = [["Cube", [1, 0, 0], [1, 0, 0, 0], [2, 2, 2]]]
        log.push_transforms(before, after)
        kind, items = log.plan("undo")
        self.assertEqual(kind, "transforms")
        self.assertEqual(items[0][1], (0, 0, 0))
        self.assertEqual(log.plan("redo")[1][0][3], (2, 2, 2))

    def test_limit(self):
        log = UndoLog(limit=3)
        for i in range(5):
            log.push("step", i + 1)
        self.assertEqual([e.steps for e in log.done], [3, 4, 5])

    def test_step_budget_drops_the_oldest_entries(self):
        log = UndoLog(capacity=lambda: 16)
        log.push("stroke", 6)
        log.push("stroke", 6)
        self.assertEqual([e.steps for e in log.done], [6])
        log.push("step", 3)
        log.push("step", 1)
        self.assertEqual([e.steps for e in log.done], [6, 3, 1])
        log.push("step", 1)
        self.assertEqual([e.steps for e in log.done], [3, 1, 1])

    def test_one_long_stroke_is_kept_over_the_budget_until_something_follows(self):
        log = UndoLog(capacity=lambda: 16)
        log.push("stroke", 50)
        self.assertEqual([e.steps for e in log.done], [50])
        log.push("step", 1)
        self.assertEqual([e.steps for e in log.done], [1])

    def test_budget_follows_the_capacity_blender_has_right_now(self):
        capacity = [256]
        log = UndoLog(capacity=lambda: capacity[0])
        self.assertEqual(log.budget(), 250)
        capacity[0] = 32
        self.assertEqual(log.budget(), 26)
        capacity[0] = 3
        self.assertEqual(log.budget(), 1)

    def test_session_log_follows_the_scene_capacity(self):
        scene = fakes.FakeScene()
        scene.capacity = 16
        session = Session(scene)
        for _ in range(30):
            session.undo_log.push("step", 1)
        self.assertEqual(len(session.undo_log.done), 10)

    def test_entries_without_blender_steps_do_not_use_the_budget(self):
        log = UndoLog(capacity=lambda: 8)
        for i in range(5):
            log.push_values([("m", "p", i)], [("m", "p", i + 1)])
        self.assertEqual(len(log.done), 5)


class SculptGrabTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 1.0), radius=0.2)
        self.scene.add("Other", (0.0, 0.0, 1.05), radius=0.01)
        self.scene.sculpt_object = "Blob"
        self.scene.selection = ["Blob"]
        self.session = Session(self.scene)

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def grab_and_turn(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 1.1)))
        self.assertEqual(self.session.grab.view()["near"], {"right": "Blob"})
        self.step(1, fakes.hand_at((0.0, 0.0, 1.1), squeeze=1.0))
        self.step(2, fakes.hand_at((1.0, 0.0, 1.1), rot=TURN, squeeze=1.0))

    def test_grip_near_holds_the_sculpted_object_with_rotation(self):
        self.grab_and_turn()
        loc, rot = self.scene.get_pose("Blob")
        self.assertTrue(mathx.distance(loc, (1.0, 0.0, 1.0)) < 1e-9)
        self.assertLess(mathx.q_angle(rot, TURN), 1e-6)
        self.assertEqual(self.scene.get_pose("Other")[0], (0.0, 0.0, 1.05))
        self.step(3, fakes.hand_at((1.0, 0.0, 1.1), rot=TURN))
        self.assertEqual(self.scene.undo_steps, [])
        self.assertEqual(self.scene.selection, ["Blob"])
        entry = self.session.undo_log.last()
        self.assertEqual(entry.kind, "transforms")
        kind, items = self.session.history("undo")
        self.assertEqual((kind, items[0][0], items[0][1]), ("transforms", "Blob", (0.0, 0.0, 1.0)))
        self.assertEqual(self.session.history("redo")[1][0][1], loc)

    def test_grip_far_moves_the_world(self):
        events = self.step(0, fakes.hand_at((0.0, 0.0, 3.0), squeeze=1.0))
        self.assertEqual([e.button for e in events], ["squeeze"])
        self.assertEqual(self.session.grab.view()["held"], {})

    def test_undo_while_holding_cancels_the_move(self):
        self.session.undo_log.push("stroke", 3)
        self.grab_and_turn()
        self.assertEqual(self.session.history("undo"), ("none", None))
        self.assertEqual(self.scene.get_pose("Blob"), ((0.0, 0.0, 1.0), mathx.IDENTITY_Q))
        self.assertEqual(self.session.grab.view()["held"], {})
        self.assertEqual(self.session.undo_log.last(), Entry("stroke", 3))

    def test_second_hand_scales_and_records_scale(self):
        self.grab_and_turn()
        self.step(3, fakes.hand_at((1.0, 0.0, 1.1), rot=TURN, squeeze=1.0),
                  left=fakes.hand_at((1.0, 0.5, 1.1), squeeze=1.0))
        self.step(4, fakes.hand_at((1.0, 0.0, 1.1), rot=TURN, squeeze=1.0),
                  left=fakes.hand_at((1.0, 1.0, 1.1), squeeze=1.0))
        self.step(5, fakes.hand_at((1.0, 0.0, 1.1), rot=TURN), left=fakes.hand_at((1.0, 1.0, 1.1)))
        entry = self.session.undo_log.last()
        self.assertAlmostEqual(entry.after[0][3][0], 2.0)
        self.assertEqual(entry.before[0][3], (1.0, 1.0, 1.0))

    def test_object_mode_undo_drops_hold_and_undoes_in_blender(self):
        self.scene.sculpt_object = None
        self.grab_and_turn()
        self.assertEqual(self.session.history("undo"), ("blender", 1))
        self.assertEqual(self.session.grab.view()["held"], {})


if __name__ == "__main__":
    unittest.main()


class IconDataTests(unittest.TestCase):
    def test_parse_triangles(self):
        from vrmodeler.core.icondata import parse_triangles
        data = b"VCO\x00\xff\xff\x00\x00" + bytes([0, 0, 255, 0, 0, 255]) + bytes([255, 0, 0, 255] * 3)
        points, colors = parse_triangles(data)
        self.assertEqual(points, [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)])
        self.assertEqual(colors[0], (1.0, 0.0, 0.0, 1.0))
        self.assertIsNone(parse_triangles(b"PNG"))
