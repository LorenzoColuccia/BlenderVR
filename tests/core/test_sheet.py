import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from vrmodeler.core import blade, mathx, sheet

SHAPE = {"origin": (0.0, 0.0, 1.0), "forward": (0.0, 1.0, 0.0), "up": (0.0, 0.0, 1.0),
         "normal": (1.0, 0.0, 0.0), "length": blade.LENGTH, "half_height": blade.HALF_HEIGHT,
         "scale": 1.0}


def corners(triangles):
    return [point for point, _ in triangles], [alpha for _, alpha in triangles]


class FadeTests(unittest.TestCase):
    def test_the_fade_is_full_near_the_middle_and_zero_at_the_edge(self):
        self.assertEqual(sheet.fade(0.0), 1.0)
        self.assertEqual(sheet.fade(sheet.START), 1.0)
        self.assertEqual(sheet.fade(1.0), 0.0)
        self.assertEqual(sheet.fade(1.5), 0.0)

    def test_the_fade_never_goes_up_and_has_no_corner_at_the_ends(self):
        values = [sheet.fade(i / 100.0) for i in range(101)]
        self.assertTrue(all(a >= b for a, b in itertools.pairwise(values)))
        self.assertLess(values[0] - values[1], 1e-9)
        self.assertLess(values[99] - values[100], 0.01)


class RibbonTests(unittest.TestCase):
    def path(self):
        return [(float(i), 0.0, 0.0) for i in range(5)]

    def test_every_row_of_the_sheet_is_made_of_triangles_between_two_neighbours(self):
        triangles = sheet.ribbon(self.path(), (0.0, 1.0, 0.0), 0.5)
        self.assertEqual(len(triangles), 4 * 2 * sheet.ACROSS * 2 * 3)

    def test_the_sheet_is_swept_along_the_axis_and_stays_inside_the_half_width(self):
        points, _ = corners(sheet.ribbon(self.path(), (0.0, 1.0, 0.0), 0.5))
        self.assertAlmostEqual(min(p[1] for p in points), -0.5)
        self.assertAlmostEqual(max(p[1] for p in points), 0.5)
        self.assertTrue(all(abs(p[2]) < 1e-12 for p in points))

    def test_the_alpha_is_one_on_the_path_and_zero_at_the_sides(self):
        points, alphas = corners(sheet.ribbon(self.path(), (0.0, 1.0, 0.0), 0.5))
        for point, alpha in zip(points, alphas):
            if abs(point[1]) < 1e-9:
                self.assertEqual(alpha, 1.0)
            if abs(abs(point[1]) - 0.5) < 1e-9:
                self.assertEqual(alpha, 0.0)

    def test_the_weights_scale_the_alpha_of_each_point_of_the_path(self):
        triangles = sheet.ribbon(self.path(), (0.0, 1.0, 0.0), 0.5,
                                 weights=[1.0, 0.5, 0.0, 0.5, 1.0])
        points, alphas = corners(triangles)
        for point, alpha in zip(points, alphas):
            if abs(point[1]) < 1e-9 and abs(point[0] - 2.0) < 1e-9:
                self.assertEqual(alpha, 0.0)
            if abs(point[1]) < 1e-9 and abs(point[0] - 1.0) < 1e-9:
                self.assertEqual(alpha, 0.5)


class PlaneSheetTests(unittest.TestCase):
    def test_the_sheet_lies_on_the_cutting_plane(self):
        points, _ = corners(blade.sheet_of(SHAPE))
        normal, offset = blade.plane(SHAPE)[:3], blade.plane(SHAPE)[3]
        for point in points:
            self.assertAlmostEqual(mathx.dot(normal, point) - offset, 0.0, places=9)

    def test_the_sheet_has_no_hard_edge(self):
        points, alphas = corners(blade.sheet_of(SHAPE))
        self.assertEqual(max(alphas), 1.0)
        far = max(p[1] for p in points)
        behind = min(p[1] for p in points)
        top = max(p[2] for p in points)
        for point, alpha in zip(points, alphas):
            if point[1] >= far - 1e-9 or point[1] <= behind + 1e-9:
                self.assertEqual(alpha, 0.0)
            if abs(point[2] - top) < 1e-9 or abs(point[2] - (2.0 * 1.0 - top)) < 1e-9:
                self.assertEqual(alpha, 0.0)

    def test_the_sheet_reaches_beyond_the_hand_in_both_directions(self):
        points, _ = corners(blade.sheet_of(SHAPE))
        ys = [p[1] for p in points]
        self.assertLess(min(ys), -0.1)
        self.assertAlmostEqual(max(ys), blade.LENGTH)

    def test_the_sheet_follows_the_scale_of_the_world(self):
        big = dict(SHAPE, length=SHAPE["length"] * 2.0, half_height=SHAPE["half_height"] * 2.0)
        points, _ = corners(blade.sheet_of(big))
        self.assertAlmostEqual(max(p[1] for p in points), 2.0 * blade.LENGTH)

    def test_the_armed_sheet_is_more_visible_than_the_ready_one(self):
        self.assertGreater(blade.ALPHA["armed"], blade.ALPHA["ready"])


if __name__ == "__main__":
    unittest.main()
