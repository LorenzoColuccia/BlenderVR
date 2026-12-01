import math
import unittest

import fakes
from vrmodeler.core import mathx


def close(a, b, tol=1e-9):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


class MathTests(unittest.TestCase):
    def test_vector_basics(self):
        self.assertEqual(mathx.add((1, 2, 3), (1, 1, 1)), (2, 3, 4))
        self.assertEqual(mathx.cross((1, 0, 0), (0, 1, 0)), (0, 0, 1))
        self.assertAlmostEqual(mathx.length((3, 4, 0)), 5.0)
        self.assertEqual(mathx.normalize((0.0, 0.0, 0.0)), (0.0, 0.0, 0.0))
        self.assertTrue(close(mathx.lerp((0, 0, 0), (2, 2, 2), 0.5), (1, 1, 1)))

    def test_rotate_quarter_turn_about_z(self):
        q = mathx.q_from_axis_angle((0, 0, 1), math.pi / 2)
        self.assertTrue(close(mathx.q_rotate(q, (1, 0, 0)), (0, 1, 0)))

    def test_q_mul_composes_rotations(self):
        a = mathx.q_from_axis_angle((0, 0, 1), 0.3)
        b = mathx.q_from_axis_angle((1, 0, 0), 0.7)
        v = (0.2, -0.5, 0.9)
        left = mathx.q_rotate(mathx.q_mul(a, b), v)
        right = mathx.q_rotate(a, mathx.q_rotate(b, v))
        self.assertTrue(close(left, right))

    def test_pose_inverse_roundtrip(self):
        p = ((1.0, 2.0, 3.0), mathx.q_from_axis_angle((1, 1, 0), 0.8))
        both = mathx.pose_mul(p, mathx.pose_inv(p))
        self.assertTrue(mathx.pose_close(both, mathx.IDENTITY_POSE))

    def test_look_points_minus_z_along_forward(self):
        for forward in [(1, 0, 0), (0, 1, 0), (0.3, -0.4, 0.8), (0, 0, 1), (0, 0, -1)]:
            unit = mathx.normalize(forward)
            q = mathx.q_look(unit)
            self.assertTrue(close(mathx.pose_forward(((0, 0, 0), q)), unit, 1e-9))

    def test_look_keeps_up_vertical(self):
        q = mathx.q_look((1.0, 0.0, 0.0))
        self.assertTrue(close(mathx.q_rotate(q, (0, 1, 0)), (0, 0, 1)))

    def test_from_axes_identity(self):
        q = mathx.q_from_axes((1, 0, 0), (0, 1, 0), (0, 0, 1))
        self.assertTrue(close(q, mathx.IDENTITY_Q))

    def test_angle_between_quaternions(self):
        q = mathx.q_from_axis_angle((0, 1, 0), 0.5)
        self.assertAlmostEqual(mathx.q_angle(mathx.IDENTITY_Q, q), 0.5)


if __name__ == "__main__":
    unittest.main()
