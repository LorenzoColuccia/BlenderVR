import unittest

import fakes

from vrmodeler.core import mathx, sculpt, shape_tool
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import BRUSH, SHAPE
from vrmodeler.core.undolog import Entry

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def pen(x, trigger=0.0, stick=(0.0, 0.0), rot=LEVEL, y=0.0):
    return fakes.hand_at((x, y, 1.0), rot=rot, trigger=trigger, stick=stick)


def middle(shape):
    vertices = shape["vertices"]
    return tuple(sum(v[i] for v in vertices) / len(vertices) for i in range(3))


class ShapeToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.buzz, self.notes = [], []
        self.session = Session(self.scene, haptics=lambda *args: self.buzz.append(args))
        self.session.shape.note = lambda kind, data: self.notes.append((kind, data))
        self.session.tool_state.choose(SHAPE)
        self.session.tool_state.uniform = False

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def stamp(self, t=1):
        self.step(t, pen(0.0))
        self.step(t + 1, pen(0.0, trigger=0.9))
        self.step(t + 2, pen(0.0))

    def test_a_ghost_shows_in_front_of_the_hand_with_the_chosen_kind_and_sign(self):
        self.step(0, pen(0.0))
        item = self.session.view()["shapes"][0]
        self.assertEqual((item["side"], item["kind"], item["sign"], item["state"]),
                         ("right", "sphere", "add", "ready"))
        self.assertTrue(mathx.distance(item["center"], (0.0, 0.0, 1.0 - shape_tool.REACH)) < 1e-9)
        self.assertAlmostEqual(item["radius"], self.session.sculpt.radius)
        self.session.tool_state.shape, self.session.tool_state.sign = "cube", "subtract"
        self.step(1, pen(0.0))
        item = self.session.view()["shapes"][0]
        self.assertEqual((item["kind"], item["sign"]), ("cube", "subtract"))

    def test_one_pull_places_one_stamp_with_one_undo_entry(self):
        self.stamp()
        self.assertEqual(len(self.scene.shapes), 1)
        shape, sign = self.scene.shapes[0]
        self.assertEqual(sign, "add")
        self.assertTrue(mathx.distance(middle(shape), (0.0, 0.0, 0.7)) < 1e-6)
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))
        self.assertEqual(self.notes, [("shape", {"kind": "sphere", "sign": "add", "points": 1,
                                                 "stamps": 1, "done": True})])
        self.assertEqual((self.scene.stamps, self.scene.commits), (1, 1))
        self.assertEqual(self.scene.sculpt_calls, [])
        self.assertEqual(self.scene.dabs, [])
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))
        self.assertEqual([amplitude for _, amplitude, _ in self.buzz], [0.2, shape_tool.FLOW_PULSE, 0.6])

    def test_holding_and_moving_lays_clay_all_along_the_path_as_one_undo_entry(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        for i in range(1, 9):
            self.step(1 + i, pen(i * radius * 0.5, trigger=0.9))
        item = self.session.view()["shapes"][0]
        self.assertEqual(item["state"], "active")
        self.assertEqual(len(item["points"]), 2)
        self.assertEqual(len(self.scene.shapes), 9)
        self.step(10, pen(4.0 * radius))
        self.assertEqual(len(self.scene.shapes), 9)
        xs = [v[0] for shape, _ in self.scene.shapes for v in shape["vertices"]]
        self.assertAlmostEqual(min(xs), -radius, places=6)
        self.assertAlmostEqual(max(xs), 4.0 * radius + radius, places=6)
        self.assertEqual((self.scene.commits, self.scene.remeshes), (1, 0))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_each_chunk_starts_where_the_last_one_ended(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        for i in range(1, 4):
            self.step(1 + i, pen(i * radius, trigger=0.9))
        spans = [(min(v[0] for v in shape["vertices"]), max(v[0] for v in shape["vertices"]))
                 for shape, _ in self.scene.shapes[1:]]
        for k, (low, high) in enumerate(spans):
            self.assertAlmostEqual(low, k * radius - radius, places=6)
            self.assertAlmostEqual(high, (k + 1) * radius + radius, places=6)

    def test_cube_and_subtract_come_from_the_tool_state_at_the_press(self):
        self.session.tool_state.shape, self.session.tool_state.sign = "cube", "subtract"
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.session.tool_state.shape, self.session.tool_state.sign = "sphere", "add"
        self.step(2, pen(0.0, trigger=0.9))
        self.assertEqual(self.session.view()["shapes"][0]["kind"], "cube")
        self.step(3, pen(0.0))
        shape, sign = self.scene.shapes[0]
        self.assertEqual((sign, len(shape["vertices"]), shape["smooth"]), ("subtract", 8, False))
        self.assertEqual(self.notes[0][1]["kind"], "cube")

    def test_a_refused_shape_leaves_a_note_and_no_undo_entry(self):
        self.scene.stamp_result = (False, "Mesh is not closed")
        self.stamp()
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.scene.commits, 0)
        self.assertEqual(self.session.tool_state.note, "Mesh is not closed")
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (0, 1))
        self.assertEqual(self.notes[0][1]["done"], False)
        self.assertAlmostEqual(self.buzz[-1][1], 0.1)
        self.scene.stamp_result = (True, None)
        self.stamp(10)
        self.assertIsNone(self.session.tool_state.note)

    def test_the_trigger_is_not_used_for_brush_strokes_while_shapes_are_on(self):
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.stamp()
        self.assertEqual(self.scene.dabs, [])
        self.assertEqual(self.session.view()["brushes"], [])

    def test_the_brush_gets_the_trigger_back_when_the_tool_changes(self):
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.session.tool_state.choose(BRUSH)
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.0))
        self.assertEqual(self.scene.shapes, [])
        self.assertEqual(self.session.view()["shapes"], [])
        self.assertTrue(self.scene.dabs)

    def test_nothing_happens_without_a_sculpt_object(self):
        self.scene.sculpt_object = None
        self.stamp()
        self.assertEqual((self.scene.shapes, self.session.view()["shapes"]), ([], []))

    def test_the_right_stick_resizes_the_shape_once(self):
        before = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, stick=(0.0, 1.0)))
        grown = self.session.sculpt.radius
        self.assertAlmostEqual(grown / before, 2.718281828 ** sculpt.RADIUS_RATE, places=6)
        self.assertAlmostEqual(self.session.view()["shapes"][0]["radius"], grown)

    def test_the_stroke_keeps_the_size_and_look_it_started_with(self):
        self.session.tool_state.shape = "cube"
        start = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.session.tool_state.shape = "sphere"
        self.step(2, pen(0.0, trigger=0.9, stick=(0.0, 1.0)))
        item = self.session.view()["shapes"][0]
        self.assertEqual((item["kind"], item["radius"]), ("cube", start))
        self.step(3, pen(0.0))
        self.assertEqual(len(self.scene.shapes[0][0]["vertices"]), 8)

    def test_losing_the_hand_or_the_mode_closes_the_stroke_with_what_was_laid(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, fakes.Hand())
        self.step(3, pen(0.0))
        self.assertEqual((len(self.scene.shapes), self.scene.commits), (1, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))
        self.step(4, pen(0.0, trigger=0.9))
        self.session.tool_state.choose(BRUSH)
        self.step(5, pen(0.0, trigger=0.9))
        self.step(6, pen(0.0))
        self.assertEqual((len(self.scene.shapes), self.scene.commits), (2, 2))
        self.assertEqual(self.scene.remeshes, 0)

    def test_closing_with_the_trigger_held_still_places_the_shape(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.session.close(commit=True)
        self.assertEqual(len(self.scene.shapes), 1)

    def test_a_very_long_stroke_keeps_a_bounded_number_of_points(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1.0, pen(0.0, trigger=0.9))
        for i in range(2, 1500):
            self.step(1.0 + i * 1e-5, pen(i * radius, trigger=0.9))
        self.assertLessEqual(len(self.session.shape.stroke["points"]), 450)
        self.step(2.0, pen(0.0))
        self.assertEqual(len(self.scene.shapes), 2)


if __name__ == "__main__":
    unittest.main()
