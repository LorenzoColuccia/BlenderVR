import unittest

from vrmodeler.core import color_spec

RED = color_spec.from_hex("#D93636")


class ColorSpecTests(unittest.TestCase):
    def test_hex_goes_both_ways(self):
        self.assertEqual(color_spec.to_hex((1.0, 0.0, 0.5)), "#FF0080")
        self.assertEqual(color_spec.to_hex((2.0, -1.0, 0.2)), "#FF0033")
        self.assertEqual(color_spec.to_hex(RED), "#D93636")
        self.assertEqual(color_spec.from_hex("nonsense"), color_spec.GREY)
        self.assertEqual(color_spec.from_hex(None), color_spec.GREY)

    def test_the_palette_is_twelve_valid_colours(self):
        self.assertEqual(len(color_spec.PALETTE), 12)
        for code in color_spec.PALETTE:
            self.assertEqual(color_spec.to_hex(color_spec.from_hex(code)), code)

    def test_the_remembered_hsv_is_kept_while_it_still_matches_the_colour(self):
        remembered = (0.3, 0.5, 0.8)
        rgb = color_spec.to_rgb(remembered)
        self.assertEqual(color_spec.resolve(rgb, remembered), remembered)
        other = color_spec.resolve((0.1, 0.2, 0.9), remembered)
        self.assertAlmostEqual(color_spec.to_rgb(other)[2], 0.9, places=6)

    def test_a_grey_keeps_the_hue_the_user_had(self):
        found = color_spec.resolve((0.5, 0.5, 0.5), (0.7, 0.9, 0.4))
        self.assertEqual(found[0], 0.7)
        self.assertEqual(found[1], 0.0)
        self.assertAlmostEqual(found[2], 0.5)

    def test_one_channel_changes_and_is_clamped(self):
        self.assertEqual(color_spec.with_channel((0.1, 0.2, 0.3), 1, 0.9), (0.1, 0.9, 0.3))
        self.assertEqual(color_spec.with_channel((0.1, 0.2, 0.3), 2, 4.0), (0.1, 0.2, 1.0))

    def test_the_labels_name_the_channel_in_its_units(self):
        hsv = (0.5, 0.456, 0.8)
        self.assertEqual([color_spec.label(i, hsv) for i in range(3)], ["Hue 180", "Sat 46%", "Val 80%"])


if __name__ == "__main__":
    unittest.main()
