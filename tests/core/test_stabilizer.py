import math
import random
import statistics
import unittest
from itertools import pairwise

import fakes

from vrmodeler.core import mathx, stabilizer
from vrmodeler.core.session import Session
from vrmodeler.core.shortcuts import Preferences


class RopeTests(unittest.TestCase):
    def test_the_brush_stays_while_the_hand_is_inside_the_rope(self):
        rope = stabilizer.Rope((0.0, 0.0, 0.0))
        for target in ((0.01, 0.0, 0.0), (0.0, -0.015, 0.0), (0.0, 0.0, 0.02), (0.0, 0.0, 0.0)):
            self.assertEqual(rope.follow(target, 0.02), (0.0, 0.0, 0.0))

    def test_beyond_the_rope_the_brush_is_dragged_to_exactly_its_length_from_the_hand(self):
        rope = stabilizer.Rope((0.0, 0.0, 0.0))
        point = rope.follow((0.1, 0.0, 0.0), 0.02)
        self.assertTrue(mathx.distance(point, (0.08, 0.0, 0.0)) < 1e-12)
        target = (0.08, 0.06, 0.0)
        point = rope.follow(target, 0.05)
        self.assertAlmostEqual(mathx.distance(point, target), 0.05)
        self.assertEqual(rope.follow(target, 0.05), point)

    def test_no_rope_follows_the_hand_and_a_negative_one_is_no_rope(self):
        for length in (0.0, -1.0):
            rope = stabilizer.Rope((0.0, 0.0, 0.0))
            self.assertTrue(mathx.distance(rope.follow((0.3, -0.2, 0.1), length), (0.3, -0.2, 0.1)) < 1e-12)

    def test_a_target_that_is_not_a_number_leaves_the_brush_where_it_is(self):
        rope = stabilizer.Rope((0.0, 0.0, 0.0))
        for target in ((float("nan"), 0.0, 0.0), (float("inf"), 0.0, 0.0)):
            self.assertEqual(rope.follow(target, 0.02), (0.0, 0.0, 0.0))

    def test_tremor_inside_the_rope_does_not_wobble_the_stroke(self):
        rng = random.Random(7)
        rope = stabilizer.Rope((0.0, 0.0, 0.0))
        raw, out = [], []
        for i in range(400):
            hand = (0.0005 * i + rng.uniform(-0.003, 0.003), rng.uniform(-0.003, 0.003),
                    rng.uniform(-0.003, 0.003))
            raw.append(hand)
            out.append(rope.follow(hand, 0.02))
        xs = [p[0] for p in out]
        self.assertTrue(all(b >= a - 1e-12 for a, b in pairwise(xs)))
        for axis in (1, 2):
            before = statistics.pstdev(p[axis] for p in raw)
            after = statistics.pstdev(p[axis] for p in out)
            self.assertLess(after, before / 4.0)
        self.assertLessEqual(max(mathx.distance(h, p) for h, p in zip(raw, out)), 0.02 + 1e-12)

    def test_a_curve_is_followed_with_a_lag_that_never_passes_the_rope(self):
        rope = stabilizer.Rope((0.1, 0.0, 0.0))
        for i in range(1, 200):
            angle = i * 0.05
            hand = (0.1 * math.cos(angle), 0.1 * math.sin(angle), 0.0)
            point = rope.follow(hand, 0.03)
            self.assertLessEqual(mathx.distance(hand, point), 0.03 + 1e-12)


class LengthTests(unittest.TestCase):
    def test_clean_keeps_a_sane_length_and_turns_anything_else_off(self):
        self.assertEqual(stabilizer.clean(0.03), 0.03)
        self.assertEqual(stabilizer.clean(9.0), stabilizer.MAX_LENGTH)
        for bad in (None, "a lot", True, -1.0, 0.001, float("nan"), float("inf"), [0.02]):
            self.assertEqual(stabilizer.clean(bad), 0.0, bad)

    def test_the_slider_has_an_off_zone_and_grows_without_jumps(self):
        self.assertEqual(stabilizer.unit_length(0.0), 0.0)
        self.assertEqual(stabilizer.unit_length(stabilizer.OFF_UNIT * 0.99), 0.0)
        self.assertEqual(stabilizer.unit_length(float("nan")), 0.0)
        self.assertAlmostEqual(stabilizer.unit_length(stabilizer.OFF_UNIT), stabilizer.MIN_LENGTH)
        self.assertAlmostEqual(stabilizer.unit_length(1.0), stabilizer.MAX_LENGTH)
        self.assertAlmostEqual(stabilizer.unit_length(5.0), stabilizer.MAX_LENGTH)
        lengths = [stabilizer.unit_length(i / 100.0) for i in range(101)]
        self.assertEqual(lengths, sorted(lengths))
        self.assertTrue(all(b / a < 1.1 for a, b in pairwise(lengths[5:])))

    def test_length_and_slider_position_convert_both_ways(self):
        self.assertEqual(stabilizer.length_unit(0.0), 0.0)
        for length in (0.002, 0.005, 0.02, 0.05, 0.08):
            self.assertAlmostEqual(stabilizer.unit_length(stabilizer.length_unit(length)), length)
        self.assertAlmostEqual(stabilizer.length_unit(1.0), 1.0)

    def test_labels(self):
        self.assertEqual(stabilizer.label(0.0), "Stabilizer off")
        self.assertEqual(stabilizer.label(0.02), "Stabilizer 2.0 cm")
        self.assertEqual(stabilizer.label(0.003), "Stabilizer 0.3 cm")


class PreferencesTests(unittest.TestCase):
    def test_the_length_is_saved_loaded_and_cleaned(self):
        self.assertEqual(Preferences().stabilizer, 0.0)
        self.assertEqual(Preferences({"stabilizer": 0.03}).stabilizer, 0.03)
        self.assertEqual(Preferences({"stabilizer": "x"}).stabilizer, 0.0)
        self.assertEqual(Preferences({"stabilizer": 9.0}).stabilizer, stabilizer.MAX_LENGTH)
        saved = []
        prefs = Preferences({}, saved.append)
        prefs.stabilizer = 0.04
        prefs.save()
        self.assertEqual(saved[-1]["stabilizer"], 0.04)
        self.assertEqual(Preferences(saved[-1]).stabilizer, 0.04)

    def test_a_new_session_starts_with_the_saved_length(self):
        scene = fakes.FakeScene()
        self.assertEqual(Session(scene).sculpt.stabilize, 0.0)
        scene.preferences = {"stabilizer": 0.03}
        self.assertEqual(Session(scene).sculpt.stabilize, 0.03)


if __name__ == "__main__":
    unittest.main()
