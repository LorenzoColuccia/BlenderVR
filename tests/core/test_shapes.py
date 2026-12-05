import math
import unittest

from vrmodeler.core import mathx, shape_path, shapes

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
RADIUS = 0.05


def signed_volume(shape):
    vertices, total = shape["vertices"], 0.0
    for face in shape["faces"]:
        origin = vertices[face[0]]
        for i in range(1, len(face) - 1):
            a = mathx.sub(vertices[face[i]], origin)
            b = mathx.sub(vertices[face[i + 1]], origin)
            total += mathx.dot(origin, mathx.cross(a, b))
    return total / 6.0


def open_edges(shape):
    seen = {}
    for face in shape["faces"]:
        for i in range(len(face)):
            edge = (face[i], face[(i + 1) % len(face)])
            seen[edge] = seen.get(edge, 0) + 1
    return [edge for edge, count in seen.items() if count != 1 or (edge[1], edge[0]) not in seen]


def arc(radius, count=21, height=0.0):
    return [(radius * math.cos(i * math.pi / (count - 1)), radius * math.sin(i * math.pi / (count - 1)),
             height * i / (count - 1)) for i in range(count)]


class StampTests(unittest.TestCase):
    def test_a_cube_stamp_is_a_plain_closed_box_of_the_right_size(self):
        shape = shapes.build("cube", [(0.1, 0.2, 0.3)], RIGHT, UP, RADIUS)
        self.assertEqual((len(shape["vertices"]), len(shape["faces"])), (8, 6))
        self.assertEqual(open_edges(shape), [])
        self.assertAlmostEqual(signed_volume(shape), (2.0 * RADIUS) ** 3, places=9)
        center = mathx.mul(mathx.add(shape["vertices"][0], shape["vertices"][6]), 0.5)
        self.assertTrue(mathx.distance(center, (0.1, 0.2, 0.3)) < 1e-9)
        self.assertFalse(shape["smooth"])

    def test_a_ball_stamp_is_closed_outward_and_close_to_a_ball(self):
        shape = shapes.build("sphere", [(0.0, 0.0, 0.0)], RIGHT, UP, RADIUS)
        self.assertEqual(open_edges(shape), [])
        ideal = 4.0 / 3.0 * math.pi * RADIUS ** 3
        self.assertGreater(signed_volume(shape), 0.93 * ideal)
        self.assertLess(signed_volume(shape), ideal)
        self.assertTrue(shape["smooth"])
        farthest = max(mathx.length(v) for v in shape["vertices"])
        self.assertAlmostEqual(farthest, RADIUS, places=9)

    def test_a_turned_cube_keeps_its_size_and_follows_the_hand(self):
        turn = mathx.q_look((1.0, 0.0, 0.0))
        right, up = mathx.q_rotate(turn, RIGHT), mathx.q_rotate(turn, UP)
        shape = shapes.build("cube", [(0.0, 0.0, 0.0)], right, up, RADIUS)
        self.assertAlmostEqual(signed_volume(shape), (2.0 * RADIUS) ** 3, places=9)
        for vertex in shape["vertices"]:
            self.assertAlmostEqual(mathx.length(vertex), RADIUS * math.sqrt(3.0), places=9)
        self.assertTrue(any(abs(mathx.dot(v, right)) > 0.9 * RADIUS for v in shape["vertices"]))


class StrokeTests(unittest.TestCase):
    def test_a_straight_stroke_is_a_capsule_or_a_beam(self):
        points = [(0.0, 0.0, 0.0), (0.3, 0.0, 0.0)]
        ball = shapes.build("sphere", points, RIGHT, UP, RADIUS)
        beam = shapes.build("cube", points, RIGHT, UP, RADIUS)
        self.assertEqual((open_edges(ball), open_edges(beam)), ([], []))
        self.assertAlmostEqual(signed_volume(beam), (2.0 * RADIUS) ** 2 * (0.3 + 2.0 * RADIUS), places=9)
        capsule = math.pi * RADIUS ** 2 * 0.3 + 4.0 / 3.0 * math.pi * RADIUS ** 3
        self.assertGreater(signed_volume(ball), 0.95 * capsule)
        self.assertLess(signed_volume(ball), capsule)

    def test_curved_and_looping_strokes_stay_closed_and_outward(self):
        loop = [(0.05 * math.cos(a), 0.05 * math.sin(a), 0.01 * a)
                for a in [i * 2.0 * math.pi / 30 for i in range(31)]]
        for kind in ("sphere", "cube"):
            for path in (arc(0.3), arc(0.3, height=0.2), loop):
                shape = shapes.build(kind, path, RIGHT, UP, RADIUS)
                self.assertEqual(open_edges(shape), [], kind)
                self.assertGreater(signed_volume(shape), 0.0, kind)

    def test_a_noisy_long_stroke_is_thinned_and_simplified(self):
        points = [(i * 0.001, 0.0005 * (-1) ** i, 0.0) for i in range(1500)]
        shape = shapes.build("sphere", points, RIGHT, UP, RADIUS)
        self.assertEqual(open_edges(shape), [])
        self.assertLess(len(shape["vertices"]), 3000)

    def test_the_sweep_follows_the_path_and_never_flips(self):
        shape = shapes.build("cube", arc(0.3), RIGHT, UP, RADIUS)
        low = min(v[2] for v in shape["vertices"])
        high = max(v[2] for v in shape["vertices"])
        self.assertAlmostEqual(low, -RADIUS, places=6)
        self.assertAlmostEqual(high, RADIUS, places=6)
        reach = max(v[1] for v in shape["vertices"])
        self.assertGreater(reach, 0.3)


class PathTests(unittest.TestCase):
    def test_smoothing_keeps_the_ends_and_damps_a_zigzag(self):
        points = [(float(i), 0.1 * (-1) ** i, 0.0) for i in range(9)]
        smooth = shape_path.smooth(points)
        self.assertEqual((smooth[0], smooth[-1]), (points[0], points[-1]))
        self.assertLess(max(abs(p[1]) for p in smooth[1:-1]), 0.05)
        self.assertEqual(shape_path.smooth(points[:2]), points[:2])

    def test_simplify_drops_points_on_a_line_and_keeps_a_corner(self):
        line = [(float(i), 0.0, 0.0) for i in range(10)]
        self.assertEqual(shape_path.simplify(line, 0.01), [line[0], line[-1]])
        corner = line[:5] + [(4.0, float(i), 0.0) for i in range(1, 5)]
        kept = shape_path.simplify(corner, 0.01)
        self.assertIn((4.0, 0.0, 0.0), kept)
        self.assertEqual(len(kept), 3)

    def test_thin_halves_only_what_is_too_long(self):
        short = [(float(i), 0.0, 0.0) for i in range(shape_path.MAX_POINTS)]
        self.assertEqual(shape_path.thin(short), short)
        longer = short + [(0.0, 1.0, 0.0)]
        self.assertEqual(len(shape_path.thin(longer)), (len(longer) + 1) // 2)

    def test_frames_are_orthonormal_and_a_flat_path_keeps_its_side(self):
        for path in (arc(0.3), arc(0.3, height=0.2)):
            for u, v, t in shape_path.frames(path, RIGHT, (0.0, 0.0, 1.0)):
                self.assertAlmostEqual(mathx.length(u), 1.0, places=9)
                self.assertAlmostEqual(mathx.dot(u, v), 0.0, places=9)
                self.assertAlmostEqual(mathx.dot(v, t), 0.0, places=9)
        for _, v, _ in shape_path.frames(arc(0.3), RIGHT, (0.0, 0.0, 1.0)):
            self.assertAlmostEqual(v[2], 1.0, places=9)

    def test_a_single_point_uses_the_hand_orientation(self):
        frame = shape_path.frames([(1.0, 2.0, 3.0)], RIGHT, UP)
        self.assertEqual(frame, [(RIGHT, UP, mathx.cross(RIGHT, UP))])

    def test_perpendicular_copes_with_a_hint_along_the_direction(self):
        direction = (0.0, 0.0, 1.0)
        for hint in ((0.0, 0.0, 1.0), (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)):
            side = shape_path.perpendicular(direction, hint)
            self.assertAlmostEqual(mathx.length(side), 1.0, places=9)
            self.assertAlmostEqual(mathx.dot(side, direction), 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
