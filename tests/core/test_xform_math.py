import math
import unittest

from vrmodeler.core import mathx, xform_lines, xform_math

X, Y, Z = xform_math.AXES["x"], xform_math.AXES["y"], xform_math.AXES["z"]


def close(a, b, places=6):
    for p, q in zip(a, b):
        assert abs(p - q) < 10 ** -places, (a, b)


def item(name, loc, rot=mathx.IDENTITY_Q, scale=(1.0, 1.0, 1.0)):
    return (name, (loc, rot), scale)


class MoveTests(unittest.TestCase):
    def test_a_free_move_follows_the_hand_exactly(self):
        offset = xform_math.move_offset((0, 0, 0), (0.1, -0.2, 0.3), None)
        close(offset, (0.1, -0.2, 0.3))

    def test_a_locked_move_keeps_only_the_part_along_the_axis(self):
        close(xform_math.move_offset((0, 0, 0), (0.1, -0.2, 0.3), Y), (0.0, -0.2, 0.0))
        close(xform_math.move_offset((1, 1, 1), (1.5, 1.5, 0.5), Z), (0.0, 0.0, -0.5))

    def test_moved_shifts_every_object_and_leaves_rotation_and_scale(self):
        rot = mathx.q_from_axis_angle(Z, 0.5)
        found = xform_math.moved([item("a", (0, 0, 0), rot, (2, 2, 2)), item("b", (1, 0, 0))],
                                 (0.0, 1.0, 0.0))
        self.assertEqual([n for n, *_ in found], ["a", "b"])
        close(found[0][1], (0, 1, 0))
        close(found[1][1], (1, 1, 0))
        self.assertEqual(found[0][2:], (rot, (2, 2, 2)))


class RotateTests(unittest.TestCase):
    def test_no_hand_turn_is_no_rotation(self):
        turn = xform_math.rotation_offset(mathx.IDENTITY_Q, mathx.IDENTITY_Q, None)
        close(turn, mathx.IDENTITY_Q)

    def test_a_free_turn_is_the_hand_turn(self):
        start = mathx.q_from_axis_angle(X, 0.3)
        now = mathx.q_mul(mathx.q_from_axis_angle(Y, 0.7), start)
        close(xform_math.rotation_offset(start, now, None), mathx.q_from_axis_angle(Y, 0.7))

    def test_a_locked_turn_keeps_only_the_twist_around_the_axis(self):
        now = mathx.q_mul(mathx.q_from_axis_angle(Z, 0.8), mathx.q_from_axis_angle(X, 0.4))
        turn = xform_math.rotation_offset(mathx.IDENTITY_Q, now, Z)
        self.assertAlmostEqual(math.radians(xform_math.angle_of(turn)), math.radians(
            xform_math.angle_of(mathx.q_from_axis_angle(Z, 0.8))), delta=0.15)
        close(mathx.q_rotate(turn, X)[2:], (0.0,), 6)
        close(mathx.q_rotate(turn, Z), Z)

    def test_a_turn_with_no_part_along_the_axis_is_nothing(self):
        turn = xform_math.rotation_offset(mathx.IDENTITY_Q, mathx.q_from_axis_angle(X, math.pi), Z)
        close(turn, mathx.IDENTITY_Q)

    def test_rotated_turns_the_positions_around_the_pivot_and_the_objects_with_them(self):
        turn = mathx.q_from_axis_angle(Z, math.pi / 2.0)
        found = xform_math.rotated([item("a", (2, 0, 0)), item("b", (1, 1, 0))], (1, 0, 0), turn)
        close(found[0][1], (1, 1, 0))
        close(found[1][1], (0, 0, 0))
        close(mathx.q_rotate(found[0][2], X), (0, 1, 0))

    def test_the_angle_text_and_helper(self):
        self.assertAlmostEqual(xform_math.angle_of(mathx.q_from_axis_angle(Y, math.radians(35))), 35.0)
        self.assertEqual(xform_math.text("rotate", rotation=mathx.q_from_axis_angle(Y, math.radians(35))),
                         "Rotate 35 deg")


class ScaleTests(unittest.TestCase):
    def test_moving_the_hand_away_from_the_pivot_grows_and_closer_shrinks(self):
        self.assertAlmostEqual(xform_math.scale_factor((0, 0, 0), (0, 0, 1), (0, 0, 2), None), 2.0)
        self.assertAlmostEqual(xform_math.scale_factor((0, 0, 0), (0, 0, 1), (0, 0, 0.5), None), 0.5)

    def test_sideways_movement_does_not_scale(self):
        self.assertAlmostEqual(xform_math.scale_factor((0, 0, 0), (0, 0, 1), (1, 0, 1), None), 1.0)

    def test_the_factor_never_goes_below_a_floor(self):
        self.assertEqual(xform_math.scale_factor((0, 0, 0), (0, 0, 1), (0, 0, -5), None),
                         xform_math.MIN_FACTOR)

    def test_a_hand_on_the_pivot_still_gives_a_usable_factor(self):
        found = xform_math.scale_factor((0, 0, 0), (0, 0, 0), (0, 0, 0.1), None)
        self.assertAlmostEqual(found, 2.0)

    def test_a_locked_scale_follows_only_the_axis_and_the_side_of_the_hand(self):
        self.assertAlmostEqual(xform_math.scale_factor((0, 0, 0), (1, 5, 5), (2, -9, 0), X), 2.0)
        self.assertAlmostEqual(xform_math.scale_factor((0, 0, 0), (-1, 0, 0), (-2, 0, 0), X), 2.0)
        self.assertAlmostEqual(xform_math.scale_factor((0, 0, 0), (-1, 0, 0), (-0.5, 0, 0), X), 0.5)

    def test_free_scale_grows_the_object_and_the_gap_to_the_pivot_evenly(self):
        found = xform_math.scaled([item("a", (2, 0, 0), scale=(1, 2, 3))], (1, 0, 0), 3.0, None)
        close(found[0][1], (4, 0, 0))
        self.assertEqual(found[0][3], (3, 6, 9))

    def test_locked_scale_changes_one_local_axis_and_the_gap_along_that_axis(self):
        found = xform_math.scaled([item("a", (2, 3, 0))], (0, 0, 0), 2.0, X)
        close(found[0][1], (4, 3, 0))
        self.assertEqual(found[0][3], (2.0, 1.0, 1.0))

    def test_locked_scale_picks_the_local_axis_that_points_along_the_world_axis(self):
        turned = mathx.q_from_axis_angle(Z, math.pi / 2.0)
        found = xform_math.scaled([item("a", (0, 0, 0), turned)], (0, 0, 0), 2.0, X)
        self.assertEqual(found[0][3], (1.0, 2.0, 1.0))

    def test_the_text_of_each_mode(self):
        self.assertEqual(xform_math.text("move", (0.0, 0.123, 0.0)), "Move 12.3 cm")
        self.assertEqual(xform_math.text("scale", factor=1.4), "Scale x1.40")

    def test_the_center_of_nothing_and_of_points(self):
        close(xform_math.center([]), (0, 0, 0))
        close(xform_math.center([(0, 0, 0), (2, 4, 6)]), (1, 2, 3))


class GizmoLineTests(unittest.TestCase):
    def line(self, axis="free", active=False, hand=None):
        return xform_lines.segments({"pivot": (1.0, 2.0, 3.0), "length": 0.2, "axis": axis,
                                     "active": active, "hand": hand})

    def test_three_axes_cross_at_the_pivot_in_blender_colours(self):
        found = self.line()
        self.assertEqual(len(found), 3)
        for index, (color, ends, depth) in enumerate(found):
            self.assertFalse(depth)
            close(mathx.mul(mathx.add(*ends), 0.5), (1, 2, 3))
            self.assertAlmostEqual(mathx.length(mathx.sub(ends[1], ends[0])), 0.4)
            self.assertEqual(color[:3], xform_lines.AXIS_RGB[index])

    def test_a_locked_axis_is_longer_and_full_the_others_are_faint(self):
        found = self.line("y")
        self.assertEqual([c[3] for c, _, _ in found], [xform_lines.OFF, 1.0, xform_lines.OFF])
        lengths = [mathx.length(mathx.sub(e[1], e[0])) for _, e, _ in found]
        self.assertGreater(lengths[1], lengths[0] * 1.9)

    def test_a_rope_joins_the_pivot_to_the_hand_only_while_dragging(self):
        self.assertEqual(len(self.line(hand=(0, 0, 0))), 3)
        found = self.line(active=True, hand=(0.0, 0.0, 0.0))
        self.assertEqual(len(found), 4)
        self.assertEqual(found[3][1], [(1.0, 2.0, 3.0), (0.0, 0.0, 0.0)])
        self.assertEqual(len(self.line(active=True, hand=None)), 3)


if __name__ == "__main__":
    unittest.main()
