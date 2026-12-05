import unittest

from vrmodeler.core import labels


class SplitTests(unittest.TestCase):
    def test_a_label_that_fits_stays_on_one_line(self):
        self.assertEqual(labels.split("Clay Strips", len, 11), ["Clay Strips"])

    def test_a_long_label_breaks_at_the_most_balanced_space(self):
        self.assertEqual(labels.split("Clay Thumb", len, 8), ["Clay", "Thumb"])
        self.assertEqual(labels.split("Snake Hook", len, 6), ["Snake", "Hook"])
        self.assertEqual(labels.split("Crease Polish Brush", len, 10), ["Crease", "Polish Brush"])

    def test_a_slash_stays_on_the_first_line(self):
        self.assertEqual(labels.split("Flatten/Contrast", len, 10), ["Flatten/", "Contrast"])
        self.assertEqual(labels.split("Inflate/Deflate", len, 8), ["Inflate/", "Deflate"])

    def test_a_single_word_is_left_alone(self):
        self.assertEqual(labels.split("Subdivision", len, 4), ["Subdivision"])

    def test_one_line_only_never_breaks(self):
        self.assertEqual(labels.split("Clay Thumb", len, 4, limit=1), ["Clay Thumb"])

    def test_a_trailing_slash_is_not_a_break(self):
        self.assertEqual(labels.split("Mask/", len, 2), ["Mask/"])


if __name__ == "__main__":
    unittest.main()
