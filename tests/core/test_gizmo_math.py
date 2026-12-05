import math
import unittest

from vrmodeler.core import gizmo_lines, gizmo_math, mathx

SIZE = 0.18
PIVOT = (1.0, 2.0, 3.0)
Z = (0.0, 0.0, 1.0)


def at(offset):
    return mathx.add(PIVOT, offset)


EYE = at((0.3, -1.2, 0.5))
SIDE = at((0.0, -1.0, 0.0))
ABOVE = at((0.0, -0.4, 1.0))


def toward(origin, target):
    return origin, mathx.normalize(mathx.sub(target, origin))


class PickTests(unittest.TestCase):
    def test_each_handle_is_found_where_it_is_drawn(self):
        head = gizmo_math.SHAFT[1] * SIZE * 0.9
        ring = gizmo_math.RING * SIZE * math.cos(math.pi / 4.0)
        box = gizmo_math.BOX_AT * SIZE
        cases = [((head, 0.0, 0.0), ("move", 0)), ((0.0, head, 0.0), ("move", 1)),
                 ((0.0, 0.0, head), ("move", 2)), ((box, 0.0, 0.0), ("scale", 0)),
                 ((0.0, box, 0.0), ("scale", 1)), ((0.0, 0.0, box), ("scale", 2)),
                 ((0.0, 0.0, 0.0), ("uniform", None)), ((ring, ring, 0.0), ("rotate", 2)),
                 ((0.0, ring, ring), ("rotate", 0)), ((ring, 0.0, ring), ("rotate", 1))]
        for offset, expected in cases:
            self.assertEqual(gizmo_math.pick(*toward(EYE, at(offset)), PIVOT, SIZE), expected, offset)

    def test_a_ray_that_only_passes_near_a_handle_still_picks_it(self):
        target = at((gizmo_math.BOX_AT * SIZE, 0.0, 0.0))
        for shift in (0.0, 0.03, -0.03):
            ray = toward(EYE, mathx.add(target, (0.0, 0.0, shift)))
            self.assertEqual(gizmo_math.pick(*ray, PIVOT, SIZE), ("scale", 0), shift)
        for shift in (0.08, -0.08):
            ray = toward(EYE, mathx.add(target, (0.0, 0.0, shift)))
            self.assertIsNone(gizmo_math.pick(*ray, PIVOT, SIZE), shift)

    def test_a_ray_aimed_elsewhere_or_away_picks_nothing(self):
        self.assertIsNone(gizmo_math.pick(*toward(EYE, at((1.0, 1.0, 1.0))), PIVOT, SIZE))
        self.assertIsNone(gizmo_math.pick(*toward(EYE, at((0.0, 0.0, 0.5))), PIVOT, SIZE))
        away = mathx.normalize(mathx.sub(EYE, PIVOT))
        self.assertIsNone(gizmo_math.pick(EYE, away, PIVOT, SIZE))

    def test_the_picking_grows_with_the_size(self):
        target = at((0.0, 0.0, gizmo_math.BOX_AT * 0.36 + 0.05))
        self.assertIsNone(gizmo_math.pick(*toward(SIDE, target), PIVOT, SIZE))
        self.assertEqual(gizmo_math.pick(*toward(SIDE, target), PIVOT, 0.36), ("scale", 2))

    def test_the_closest_handle_wins(self):
        near_ring = at((gizmo_math.RING * SIZE, 0.0, 0.012))
        self.assertEqual(gizmo_math.pick(*toward(ABOVE, near_ring), PIVOT, SIZE), ("rotate", 1))
        near_cube = at((gizmo_math.BOX_AT * SIZE, 0.0, 0.0))
        self.assertEqual(gizmo_math.pick(*toward(SIDE, near_cube), PIVOT, SIZE), ("scale", 0))


class RayTests(unittest.TestCase):
    def test_the_distance_to_a_segment_clamps_at_both_ends_and_behind_the_hand(self):
        start, end = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)
        cross = gizmo_math.ray_segment_distance((0.5, -1.0, 0.3), (0.0, 1.0, 0.0), start, end)
        self.assertAlmostEqual(cross, 0.3)
        past = gizmo_math.ray_segment_distance((2.0, -1.0, 0.0), (0.0, 1.0, 0.0), start, end)
        self.assertAlmostEqual(past, 1.0)
        behind = gizmo_math.ray_segment_distance((0.5, 1.0, 0.0), (0.0, 1.0, 0.0), start, end)
        self.assertAlmostEqual(behind, 1.0)
        along = gizmo_math.ray_segment_distance((-1.0, 0.0, 0.2), (1.0, 0.0, 0.0), start, end)
        self.assertAlmostEqual(along, 0.2)

    def test_the_axis_parameter_is_where_the_ray_passes_closest_to_the_axis(self):
        axis = (1.0, 0.0, 0.0)
        reach = gizmo_math.axis_param((0.7, -2.0, 1.0), (0.0, 1.0, 0.0), (0.2, 0.0, 0.0), axis)
        self.assertAlmostEqual(reach, 0.5)
        slanted = gizmo_math.axis_param((0.0, -1.0, 0.0), mathx.normalize((1.0, 1.0, 0.0)), (0.0, 0.0, 0.0), axis)
        self.assertAlmostEqual(slanted, 1.0)

    def test_a_ray_along_the_axis_gives_no_parameter(self):
        axis = (1.0, 0.0, 0.0)
        self.assertIsNone(gizmo_math.axis_param((-1.0, 0.3, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 0.0), axis))
        near = mathx.normalize((1.0, 0.1, 0.0))
        self.assertIsNone(gizmo_math.axis_param((-1.0, 0.3, 0.0), near, (0.0, 0.0, 0.0), axis))

    def test_the_plane_hit_needs_a_ray_that_faces_the_plane_from_the_front(self):
        hit = gizmo_math.plane_hit((0.0, 0.0, 2.0), (0.0, 0.0, -1.0), (1.0, 1.0, 0.5), Z)
        self.assertEqual(hit, (0.0, 0.0, 0.5))
        self.assertIsNone(gizmo_math.plane_hit((0.0, 0.0, 2.0), (0.0, 0.0, 1.0), (0.0, 0.0, 0.5), Z))
        self.assertIsNone(gizmo_math.plane_hit((0.0, 0.0, 2.0), (1.0, 0.0, 0.0), (0.0, 0.0, 0.5), Z))
        self.assertIsNone(gizmo_math.plane_hit((0.0, 0.0, 2.0), mathx.normalize((1.0, 0.0, -0.1)), (0.0, 0.0, 0.5), Z))

    def test_a_rings_points_lie_on_its_circle(self):
        points = gizmo_math.ring_points(Z, PIVOT, SIZE)
        self.assertEqual(len(points), gizmo_math.RING_SAMPLES)
        for point in points:
            self.assertAlmostEqual(point[2], PIVOT[2])
            self.assertAlmostEqual(mathx.distance(point, PIVOT), gizmo_math.RING * SIZE)


class AngleTests(unittest.TestCase):
    def test_the_sign_follows_the_right_hand_rule(self):
        self.assertAlmostEqual(gizmo_math.signed_angle(Z, (1, 0, 0), (0, 1, 0)), math.pi / 2.0)
        self.assertAlmostEqual(gizmo_math.signed_angle(Z, (1, 0, 0), (0, -1, 0)), -math.pi / 2.0)
        self.assertAlmostEqual(abs(gizmo_math.signed_angle(Z, (1, 0, 0), (-1, 0, 0))), math.pi)

    def test_the_part_along_the_axis_does_not_count(self):
        self.assertAlmostEqual(gizmo_math.signed_angle(Z, (1, 0, 5), (0, 1, -3)), math.pi / 2.0)

    def test_a_point_on_the_axis_gives_no_angle(self):
        self.assertEqual(gizmo_math.signed_angle(Z, (1, 0, 0), (0, 0, 2)), 0.0)
        self.assertEqual(gizmo_math.signed_angle(Z, (0, 0, 0), (0, 1, 0)), 0.0)

    def test_the_labels(self):
        self.assertEqual(gizmo_math.label(("move", 0), offset=(0.1, 0, 0)), "Move 10.0 cm")
        self.assertEqual(gizmo_math.label(("rotate", 2), angle=math.pi / 2.0), "Rotate 90 deg")
        self.assertEqual(gizmo_math.label(("scale", 1), factor=1.5), "Scale x1.50")
        self.assertEqual(gizmo_math.label(("rotate", 2), angle=math.radians(270.0)), "Rotate 270 deg")


class LineTests(unittest.TestCase):
    def item(self, **extra):
        return dict({"pivot": PIVOT, "size": SIZE, "handles": gizmo_math.HANDLES, "hover": None,
                     "drag": None, "hand": None}, **extra)

    def test_every_handle_is_drawn_with_whole_segments(self):
        found = gizmo_lines.segments(self.item())
        self.assertEqual(len(found), len(gizmo_math.HANDLES))
        for color, coords, depth in found:
            self.assertEqual(len(coords) % 2, 0)
            self.assertFalse(depth)
            self.assertEqual(len(color), 4)

    def test_the_axes_use_the_theme_colours_and_the_centre_is_neutral(self):
        colors = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        found = gizmo_lines.segments(self.item(colors=colors))
        by_handle = dict(zip(gizmo_math.HANDLES, found))
        self.assertEqual(by_handle[("move", 1)][0][:3], (0.0, 1.0, 0.0))
        self.assertEqual(by_handle[("rotate", 2)][0][:3], (0.0, 0.0, 1.0))
        self.assertEqual(by_handle[("uniform", None)][0][:3], gizmo_lines.NEUTRAL)

    def test_the_hovered_handle_is_lighter_and_fuller(self):
        plain = dict(zip(gizmo_math.HANDLES, gizmo_lines.segments(self.item())))
        lit = dict(zip(gizmo_math.HANDLES, gizmo_lines.segments(self.item(hover=("move", 0)))))
        self.assertGreater(lit[("move", 0)][0][1], plain[("move", 0)][0][1])
        self.assertGreater(lit[("move", 0)][0][3], plain[("move", 0)][0][3])
        self.assertEqual(lit[("move", 1)][0], plain[("move", 1)][0])

    def test_while_dragging_only_that_handle_and_a_rope_to_the_hand_remain(self):
        found = gizmo_lines.segments(self.item(drag=("rotate", 2), hand=(1.0, 2.5, 3.0)))
        self.assertEqual(len(found), 2)
        self.assertEqual(found[1][1], [PIVOT, (1.0, 2.5, 3.0)])
        moving = gizmo_lines.segments(self.item(drag=("move", 0), hand=(1.0, 2.5, 3.0)))
        self.assertEqual(len(moving), 1)

    def test_the_lines_stay_around_the_pivot_with_the_size(self):
        for _, coords, _ in gizmo_lines.segments(self.item()):
            for point in coords:
                self.assertLess(mathx.distance(point, PIVOT), 1.6 * SIZE)


if __name__ == "__main__":
    unittest.main()
