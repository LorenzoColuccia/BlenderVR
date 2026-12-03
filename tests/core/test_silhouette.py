import math
import unittest

from vrmodeler.core import silhouette

NOTCHED = [(0.0, 10.0, 1.0), (10.0, 10.0, 1.0), (10.0, 0.0, 1.0), (4.0, 0.0, 0.5),
           (4.0, 4.0, 0.5), (0.0, 4.0, 1.0)]


def triangles_area(triangles):
    return sum(abs(silhouette.area(triangles[i:i + 3])) for i in range(0, len(triangles), 3))


class PathTests(unittest.TestCase):
    def test_a_rounded_rectangle_loses_exactly_the_corner_material(self):
        path = silhouette.rounded_path(silhouette.rect_corners((0.0, 0.0, 10.0, 6.0), 1.0))
        expected = 60.0 - (4.0 - math.pi)
        self.assertAlmostEqual(abs(silhouette.area(path)), expected, delta=0.05)
        xs, ys = [p[0] for p in path], [p[1] for p in path]
        self.assertAlmostEqual(min(xs), 0.0)
        self.assertAlmostEqual(max(xs), 10.0)
        self.assertAlmostEqual(min(ys), 0.0)
        self.assertAlmostEqual(max(ys), 6.0)

    def test_a_zero_radius_keeps_a_sharp_corner(self):
        path = silhouette.rounded_path(silhouette.rect_corners((0.0, 0.0, 4.0, 4.0), 0.0))
        self.assertEqual(len(path), 4)
        self.assertAlmostEqual(abs(silhouette.area(path)), 16.0)

    def test_a_concave_corner_is_rounded_into_the_empty_side(self):
        path = silhouette.rounded_path(NOTCHED)
        self.assertFalse(silhouette.contains(path, (2.0, 2.0)))
        self.assertTrue(silhouette.contains(path, (7.0, 2.0)))
        self.assertTrue(silhouette.contains(path, (2.0, 7.0)))
        self.assertTrue(silhouette.contains(path, (3.95, 3.95)))
        self.assertFalse(silhouette.contains(path, (3.6, 3.6)))
        self.assertFalse(silhouette.contains(path, (3.95, 0.1)))
        self.assertFalse(silhouette.contains(path, (4.02, 0.02)))

    def test_the_inside_test_follows_the_curve_of_a_corner(self):
        path = silhouette.rounded_path(silhouette.rect_corners((0.0, 0.0, 10.0, 10.0), 2.0))
        self.assertFalse(silhouette.contains(path, (0.1, 0.1)))
        self.assertTrue(silhouette.contains(path, (0.7, 0.7)))
        self.assertTrue(silhouette.contains(path, (5.0, 5.0)))
        self.assertFalse(silhouette.contains(path, (-0.1, 5.0)))


class FillTests(unittest.TestCase):
    def test_triangulation_covers_a_concave_shape_exactly(self):
        path = silhouette.rounded_path(NOTCHED)
        flat = silhouette.triangulate(path)
        self.assertEqual(len(flat) % 3, 0)
        self.assertAlmostEqual(triangles_area(flat), abs(silhouette.area(path)), places=6)

    def test_triangulation_ignores_the_winding_of_the_input(self):
        path = silhouette.rounded_path(NOTCHED)
        forward = silhouette.triangulate(path)
        backward = silhouette.triangulate(list(reversed(path)))
        self.assertAlmostEqual(triangles_area(forward), triangles_area(backward), places=6)

    def test_every_triangle_centre_is_inside_the_shape(self):
        path = silhouette.rounded_path(NOTCHED)
        flat = silhouette.triangulate(path)
        for i in range(0, len(flat), 3):
            a, b, c = flat[i:i + 3]
            centre = ((a[0] + b[0] + c[0]) / 3.0, (a[1] + b[1] + c[1]) / 3.0)
            self.assertTrue(silhouette.contains(path, centre))

    def test_a_triangle_is_left_untouched(self):
        flat = silhouette.triangulate([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)])
        self.assertEqual(len(flat), 3)

    def test_a_fan_covers_a_convex_shape(self):
        path = silhouette.rounded_path(silhouette.rect_corners((0.0, 0.0, 10.0, 6.0), 1.0))
        self.assertAlmostEqual(triangles_area(silhouette.fan(path)), abs(silhouette.area(path)),
                               places=6)


class StrokeTests(unittest.TestCase):
    def test_a_stroke_follows_the_whole_boundary(self):
        square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        flat = silhouette.stroke(square, 0.4)
        self.assertGreaterEqual(triangles_area(flat), 40.0 * 0.4 * 0.99)
        for x, y in flat:
            edge = min(abs(x), abs(x - 10.0), abs(y), abs(y - 10.0))
            self.assertLessEqual(edge, 0.2 + 1e-9)

    def test_a_stroke_has_the_same_width_on_every_side(self):
        path = silhouette.rounded_path(NOTCHED)
        flat = silhouette.stroke(path, 0.3)
        xs = [p[0] for p in flat]
        self.assertAlmostEqual(min(xs), -0.15, delta=0.01)
        self.assertAlmostEqual(max(xs), 10.15, delta=0.01)


if __name__ == "__main__":
    unittest.main()
