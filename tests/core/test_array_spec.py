import math
import unittest

import fakes

from vrmodeler.core import array_spec


class ArraySpecTests(unittest.TestCase):
    def test_clean_fills_the_defaults_and_clamps_everything(self):
        self.assertEqual(array_spec.clean(None), array_spec.DEFAULTS)
        got = array_spec.clean({"mode": "CIRCULAR", "count": 99, "spacing": -3, "angle": 7,
                                "radius": 50, "axis": 2, "sign": -1}, size=0.5)
        self.assertEqual(got, {"mode": "CIRCULAR", "count": 24, "spacing": 0.1, "angle": 15,
                               "radius": 2.0, "axis": 2, "sign": -1})

    def test_clean_ignores_junk_values(self):
        got = array_spec.clean({"mode": "SPIRAL", "count": "9", "spacing": float("nan"),
                                "angle": True, "radius": None, "axis": 5, "sign": 0})
        self.assertEqual(got, array_spec.DEFAULTS)

    def test_the_angle_snaps_to_five_degrees(self):
        self.assertEqual(array_spec.clean({"angle": 122})["angle"], 120)
        self.assertEqual(array_spec.clean({"angle": 123})["angle"], 125)

    def test_sliders_convert_both_ways(self):
        for prop, value in (("count", 7), ("spacing", 2.5), ("angle", 90), ("radius", 0.3)):
            unit = array_spec.to_unit(prop, value, 0.5)
            self.assertTrue(0.0 <= unit <= 1.0, prop)
            self.assertAlmostEqual(array_spec.from_unit(prop, unit, 0.5), value, places=6)

    def test_slider_ends_hit_the_limits_and_overshoot_is_clamped(self):
        self.assertEqual([array_spec.from_unit("count", u) for u in (-1.0, 0.0, 1.0, 2.0)],
                         [2, 2, 24, 24])
        self.assertEqual([array_spec.from_unit("angle", u) for u in (0.0, 0.995, 1.0)], [15, 360, 360])
        self.assertEqual(array_spec.from_unit("radius", 1.0, 0.5), 2.0)
        self.assertEqual(array_spec.from_unit("spacing", 0.0), 0.1)

    def test_a_flat_size_does_not_divide_by_zero(self):
        self.assertEqual(array_spec.to_unit("radius", 0.0, 0.0), 0.0)

    def test_labels_name_the_unit(self):
        self.assertEqual(array_spec.text("count", 5), "Count 5")
        self.assertEqual(array_spec.text("spacing", 1.25), "Spacing 1.25x")
        self.assertEqual(array_spec.text("angle", 180), "Angle 180 deg")
        self.assertEqual(array_spec.text("radius", 0.123), "Radius 12.3 cm")

    def test_a_full_ring_spreads_the_copies_over_all_the_turn(self):
        self.assertAlmostEqual(array_spec.step(4, 360), math.pi / 2.0)
        self.assertAlmostEqual(array_spec.step(5, 360), 2.0 * math.pi / 5.0)

    def test_a_partial_ring_puts_the_last_copy_on_the_angle(self):
        self.assertAlmostEqual(array_spec.step(3, 180), math.pi / 2.0)
        self.assertAlmostEqual(array_spec.step(2, 90), math.pi / 2.0)

    def test_the_default_radius_keeps_the_copies_apart_and_stays_in_range(self):
        for count in (2, 3, 6, 12, 24):
            radius = array_spec.default_radius(0.2, count)
            self.assertTrue(0.0 < radius <= array_spec.RADIUS_FACTOR * 0.2, count)
        far = 2.0 * array_spec.default_radius(0.2, 6) * math.sin(math.pi / 6.0)
        self.assertGreater(far, 0.2)

    def test_the_fake_scene_starts_from_the_same_defaults(self):
        scene = fakes.FakeScene()
        scene.array_start("CIRCULAR")
        expected = dict(array_spec.clean({"mode": "CIRCULAR"}), size=0.5)
        self.assertEqual(scene.array_state(), expected)


if __name__ == "__main__":
    unittest.main()
