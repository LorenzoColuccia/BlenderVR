import unittest
from itertools import pairwise

import fakes
from test_sculpt import DOWN, pen

from vrmodeler.core import mathx, overlay, sculpt
from vrmodeler.core.session import Session


class StabilizedStrokeTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 0.5
        self.session = Session(self.scene)
        self.session.sculpt.stabilize = 0.02
        self.notes = []
        self.session.sculpt.note = lambda kind, data: self.notes.append((kind, data))

    def step(self, t, hand, scale=1.0):
        frame = fakes.frame(t, right=hand)
        frame.nav = ((0.0, 0.0, 0.0), mathx.IDENTITY_Q, scale)
        return self.session.step(frame)

    def brush(self):
        return self.session.view()["brushes"][0]

    def tips(self):
        return [dab[0][-1] for dab in self.scene.dabs]

    def test_the_brush_waits_while_the_hand_stays_inside_the_rope(self):
        self.step(0, pen(0.0, trigger=0.8))
        for t, x in enumerate((0.004, -0.006, 0.012, 0.018), start=1):
            self.step(t, pen(x, trigger=0.8))
        self.assertEqual(len(self.scene.dabs), 1)
        brush = self.brush()
        self.assertEqual(brush["center"], (0.0, 0.0, 0.5))
        self.assertEqual(brush["pull"], (0.018, 0.0, 0.5))
        self.assertEqual(self.session.sculpt.anchor, (0.0, 0.0, 0.5))

    def test_past_the_rope_the_brush_trails_the_hand_by_its_length_and_dabs_with_spacing(self):
        self.step(0, pen(0.0, trigger=0.8))
        for t in range(1, 11):
            self.step(t, pen(0.01 * t, trigger=0.8))
        brush = self.brush()
        self.assertAlmostEqual(brush["center"][0], 0.08)
        self.assertAlmostEqual(brush["pull"][0], 0.1)
        xs = [tip[0] for tip in self.tips()]
        spacing = sculpt.SPACING * self.session.sculpt.radius
        self.assertGreater(len(xs), 3)
        self.assertTrue(all(b - a >= spacing - 1e-12 for a, b in pairwise(xs)))
        self.assertAlmostEqual(self.session.sculpt.anchor[0], 0.08)

    def test_tremor_of_a_few_millimetres_does_not_reach_the_dabs(self):
        def shake(stabilize):
            self.setUp()
            self.session.sculpt.stabilize = stabilize
            for t in range(80):
                wobble = 0.003 if t % 2 else -0.003
                self.step(t, fakes.hand_at((0.002 * t, wobble, 1.0), rot=DOWN, trigger=0.8))
            tips = self.tips()
            return tips, [abs(tip[1]) for tip in tips[len(tips) // 2:]]

        _, loose = shake(0.0)
        tips, calm = shake(0.02)
        self.assertGreater(max(loose), 0.0029)
        self.assertLess(max(calm), 0.001)
        xs = [tip[0] for tip in tips]
        self.assertGreater(len(xs), 5)
        self.assertTrue(all(b > a for a, b in pairwise(xs)))

    def test_the_rope_follows_the_world_scale(self):
        self.step(0, pen(0.0, trigger=0.8), scale=3.0)
        self.step(1, pen(0.1, trigger=0.8), scale=3.0)
        self.assertAlmostEqual(self.brush()["center"][0], 0.1 - 0.02 * 3.0)

    def test_the_first_dab_is_where_the_hand_is_and_the_stroke_ends_where_the_brush_is(self):
        self.step(0, pen(0.0, trigger=0.8))
        self.assertEqual(self.tips()[0], (0.0, 0.0, 0.5))
        self.step(1, pen(0.2, trigger=0.8))
        self.step(2, pen(0.2))
        self.assertEqual(self.notes, [("stroke", {"hand": "right", "dabs": 2, "failed": 0,
                                                    "rope_cm": 2.0})])
        self.assertAlmostEqual(self.tips()[-1][0], 0.18)
        self.step(3, pen(0.2))
        self.assertNotIn("pull", self.brush())

    def test_a_new_stroke_starts_on_the_hand_not_on_the_old_rope_end(self):
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(0.2, trigger=0.8))
        self.step(2, pen(0.2))
        self.step(3, pen(0.5, trigger=0.8))
        self.assertEqual(self.tips()[-1], (0.5, 0.0, 0.5))

    def test_brushes_that_drag_the_surface_follow_the_hand_without_a_rope(self):
        self.scene.brush_kind = "GRAB"
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(0.01, trigger=0.8))
        self.step(2, pen(0.1, trigger=0.8))
        self.assertEqual(self.tips()[-1], (0.1, 0.0, 0.5))
        self.assertNotIn("pull", self.brush())
        self.step(3, pen(0.1))
        self.assertNotIn("rope_cm", self.notes[-1][1])

    def test_a_brush_with_a_direction_gets_the_stabilized_path(self):
        self.scene.brush_kind = "CLAY_STRIPS"
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(0.02, trigger=0.8))
        self.step(2, pen(0.1, trigger=0.8))
        previous, tip = self.scene.dabs[-1][0]
        self.assertAlmostEqual(tip[0], 0.08)
        self.assertLess(previous[0], tip[0])

    def test_without_a_length_nothing_changes(self):
        self.session.sculpt.stabilize = 0.0
        self.step(0, pen(0.0, trigger=0.8))
        self.step(1, pen(0.1, trigger=0.8))
        self.assertEqual(self.tips()[-1], (0.1, 0.0, 0.5))
        self.assertNotIn("pull", self.brush())

    def test_the_rope_is_drawn_from_the_brush_to_the_hand_only_while_stroking(self):
        self.step(0, pen(0.0))
        self.assertEqual([c for c in overlay.segments(self.session.view())
                          if c[0] == overlay.COLORS["rope"]], [])
        self.step(1, pen(0.0, trigger=0.8))
        self.step(2, pen(0.1, trigger=0.8))
        lines = [c for c in overlay.segments(self.session.view()) if c[0] == overlay.COLORS["rope"]]
        self.assertEqual(len(lines), 1)
        _, coords, depth = lines[0]
        self.assertAlmostEqual(coords[0][0], 0.08)
        self.assertAlmostEqual(coords[1][0], 0.1)
        self.assertFalse(depth)
        self.step(3, pen(0.1))
        self.assertEqual([c for c in overlay.segments(self.session.view())
                          if c[0] == overlay.COLORS["rope"]], [])


if __name__ == "__main__":
    unittest.main()
