import math
import unittest
from collections import Counter
from itertools import pairwise

from vrmodeler.core import knife, knife_plane, mathx

REACH = 3.0


def circle(radius=0.1, count=40, plane=lambda x, y: (x, y, 0.0), turns=1.0):
    return [plane(radius * math.cos(2.0 * math.pi * turns * i / count),
                  radius * math.sin(2.0 * math.pi * turns * i / count)) for i in range(count + 1)]


def arc(count=30, depth=0.0):
    return [(-0.15 + 0.3 * i / count, 0.04 * math.sin(math.pi * i / count), depth)
            for i in range(count + 1)]


def volume(shape):
    vertices = shape["vertices"]
    total = 0.0
    for face in shape["faces"]:
        for i in range(1, len(face) - 1):
            total += mathx.dot(vertices[face[0]], mathx.cross(vertices[face[i]],
                                                              vertices[face[i + 1]]))
    return total / 6.0


def watertight(shape):
    edges = Counter()
    for face in shape["faces"]:
        for i in range(len(face)):
            edges[(face[i], face[(i + 1) % len(face)])] += 1
    return all(count == 1 and edges[(b, a)] == 1 for (a, b), count in edges.items())


class PlaneTests(unittest.TestCase):
    def test_the_normal_is_the_best_fit_plane_turned_towards_the_hint(self):
        points = circle()
        for hint, expected in (((0.0, 0.0, 1.0), 1.0), ((0.0, 0.0, -1.0), -1.0)):
            _, normal, _ = knife_plane.fit(points, hint, 0.002)
            self.assertAlmostEqual(normal[2], expected, places=6)

    def test_a_tilted_plane_is_found(self):
        tilt = mathx.normalize((1.0, 2.0, 3.0))
        side = mathx.normalize(mathx.cross(tilt, (0.0, 0.0, 1.0)))
        up = mathx.cross(tilt, side)
        points = circle(plane=lambda x, y: mathx.add(mathx.mul(side, x), mathx.mul(up, y)))
        _, normal, axes = knife_plane.fit(points, tilt, 0.002)
        self.assertAlmostEqual(abs(mathx.dot(normal, tilt)), 1.0, places=6)
        self.assertAlmostEqual(mathx.dot(mathx.cross(axes[0], axes[1]), normal), 1.0, places=6)

    def test_a_straight_stroke_uses_the_hint_for_the_beam_direction(self):
        line = [(0.01 * i, 0.0, 0.0) for i in range(20)]
        _, normal, _ = knife_plane.fit(line, (0.0, 0.3, -1.0), 0.002)
        self.assertAlmostEqual(abs(normal[0]), 0.0, places=6)
        self.assertGreater(mathx.dot(normal, (0.0, 0.3, -1.0)), 0.9)

    def test_flatten_and_lift_are_inverse(self):
        center, _, axes = knife_plane.fit(circle(), (0.0, 0.0, 1.0), 0.002)
        point = (0.03, 0.04, 0.0)
        back = knife_plane.lift(knife_plane.flatten([point], center, axes)[0], center, axes)
        self.assertLess(mathx.distance(back, point), 1e-9)


class CutterTests(unittest.TestCase):
    def test_an_open_curve_becomes_a_closed_half_space_prism(self):
        shape, text = knife.cutter(arc(), (0.0, 0.0, 1.0), REACH)
        self.assertIsNone(text)
        self.assertTrue(watertight(shape))
        self.assertGreater(volume(shape), 0.0)
        xs = [v[0] for v in shape["vertices"]]
        self.assertGreater(max(xs) - min(xs), REACH)
        self.assertEqual({round(abs(v[2]), 6) for v in shape["vertices"]}, {REACH})

    def test_a_closed_curve_cuts_out_what_it_encloses(self):
        shape, text = knife.cutter(circle(0.1, 48), (0.0, 0.0, 1.0), 1.0)
        self.assertIsNone(text)
        self.assertTrue(watertight(shape))
        self.assertAlmostEqual(volume(shape), math.pi * 0.1 ** 2 * 2.0, delta=0.005)

    def test_the_loop_may_be_left_a_little_open(self):
        points = circle(0.1, 48)[:-6]
        shape, _ = knife.cutter(points, (0.0, 0.0, 1.0), 1.0)
        self.assertLess(volume(shape), 2.0 * math.pi * 0.1 ** 2 * 1.05)
        self.assertLess(volume(shape), 20.0)

    def test_the_cutter_works_in_any_plane(self):
        tilt = mathx.normalize((1.0, 2.0, 3.0))
        side = mathx.normalize(mathx.cross(tilt, (0.0, 0.0, 1.0)))
        up = mathx.cross(tilt, side)
        points = circle(plane=lambda x, y: mathx.add(mathx.mul(side, x), mathx.mul(up, y)))
        shape, _ = knife.cutter(points, tilt, 1.0)
        self.assertTrue(watertight(shape))
        self.assertAlmostEqual(volume(shape), math.pi * 0.01 * 2.0, delta=0.005)

    def test_a_stroke_drawn_backwards_gives_a_valid_cutter_too(self):
        shape, text = knife.cutter(list(reversed(arc())), (0.0, 0.0, 1.0), REACH)
        self.assertIsNone(text)
        self.assertTrue(watertight(shape))
        self.assertGreater(volume(shape), 0.0)

    def test_a_straight_stroke_cuts_along_a_plane_through_the_hint(self):
        line = [(0.01 * i, 0.0, 0.0) for i in range(20)]
        shape, text = knife.cutter(line, (0.0, 0.0, 1.0), REACH)
        self.assertIsNone(text)
        self.assertTrue(watertight(shape))

    def test_scale_changes_what_counts_as_short(self):
        short = [(0.01 * i, 0.0, 0.0) for i in range(3)]
        self.assertEqual(knife.cutter(short, (0.0, 0.0, 1.0), REACH)[1], "Draw a longer curve")
        self.assertEqual(knife.cutter(short[:1], (0.0, 0.0, 1.0), REACH)[1],
                         "Draw a longer curve")
        wide = [(0.2 * i, 0.0, 0.0) for i in range(3)]
        self.assertIsNone(knife.cutter(wide, (0.0, 0.0, 1.0), REACH, scale=5.0)[1])

    def test_a_curve_that_crosses_itself_is_refused(self):
        legs = ((0.0, 0.0), (0.3, 0.0), (0.3, 0.1), (0.05, 0.1), (0.05, -0.3))
        for end in (legs, legs[:4] + ((0.05, -0.1),)):
            path = []
            for (x0, y0), (x1, y1) in pairwise(end):
                path += [(x0 + (x1 - x0) * i / 30, y0 + (y1 - y0) * i / 30, 0.0) for i in range(30)]
            self.assertEqual(knife.cutter(path, (0.0, 0.0, 1.0), REACH),
                             (None, "Draw a simpler curve"))

    def test_a_long_scribble_stays_within_the_vertex_budget(self):
        scribble = [(0.001 * i, 0.03 * math.sin(i * 0.3), 0.0) for i in range(400)]
        shape, text = knife.cutter(scribble, (0.0, 0.0, 1.0), REACH)
        if shape is not None:
            self.assertLessEqual(len(shape["vertices"]), 2 * (knife.MAX_VERTICES + 3))
            self.assertTrue(watertight(shape))
        else:
            self.assertEqual(text, "Draw a simpler curve")


if __name__ == "__main__":
    unittest.main()
