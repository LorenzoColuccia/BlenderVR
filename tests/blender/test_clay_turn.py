import math
import unittest

import bl
import numpy as np
from volumekit import RIGHT, UP, edge_uses, enclosed

from vrmodeler.blender import clay_stamps, clay_volume


def turned(angle):
    return (math.cos(angle), math.sin(angle), 0.0), (-math.sin(angle), math.cos(angle), 0.0)


def cube(angle=0.0, radius=0.04):
    return clay_volume.ClayVolume("cube", radius, *turned(angle))


def grown(volume, *poses):
    for point, angle in poses:
        volume.grow(point, *turned(angle))
    volume.settle()
    return volume.shape()


class PressTests(unittest.TestCase):
    def test_a_cube_pressed_turned_is_a_turned_box(self):
        shape = grown(cube(math.pi / 4.0), ((0.0, 0.0, 0.0), math.pi / 4.0))
        voxel = 0.04 / clay_volume.DIVISIONS
        self.assertAlmostEqual(float(shape["vertices"][:, 0].max()), 0.04 * math.sqrt(2.0), delta=voxel)
        self.assertAlmostEqual(float(shape["vertices"][:, 2].max()), 0.04, delta=voxel)
        self.assertAlmostEqual(enclosed(shape) / 0.08 ** 3, 1.0, delta=0.05)

    def test_without_a_hand_pose_the_cube_keeps_its_orientation(self):
        volume = cube()
        before = [axis.copy() for axis in volume.frame]
        for i in range(30):
            volume.grow((0.01 * i, 0.01 * i, 0.0))
        for axis, was in zip(volume.frame, before):
            self.assertTrue(np.array_equal(axis, was))


class FollowTests(unittest.TestCase):
    def test_turning_the_hand_turns_the_cube_as_it_goes(self):
        volume = cube()
        poses = [((0.01 * i, 0.0, 0.0), i * math.pi / 40.0) for i in range(21)]
        shape = grown(volume, *poses)
        self.assertEqual(set(edge_uses(shape)), {2})
        self.assertTrue(np.allclose(volume.frame[0], turned(20 * math.pi / 40.0)[0], atol=1e-5))
        straight = grown(cube(), *[((0.01 * i, 0.0, 0.0), 0.0) for i in range(21)])
        self.assertGreater(enclosed(shape), 1.05 * enclosed(straight))

    def test_a_big_turn_in_one_frame_is_swept_not_jumped(self):
        shape = grown(cube(), ((0.0, 0.0, 0.0), 0.0), ((0.0, 0.0, 0.0), math.pi / 2.0))
        self.assertEqual(set(edge_uses(shape)), {2})
        disc = 4.0 * math.pi * 0.04 ** 3
        self.assertAlmostEqual(enclosed(shape) / disc, 1.0, delta=0.08)

    def test_turning_in_place_counts_a_tiny_turn_does_not(self):
        volume = cube()
        self.assertTrue(volume.grow((0.0, 0.0, 0.0), *turned(0.0)))
        self.assertFalse(volume.grow((0.0, 0.0, 0.0), *turned(0.001)))
        self.assertTrue(volume.grow((0.0, 0.0, 0.0), *turned(0.3)))
        self.assertTrue(np.allclose(volume.frame[0], turned(0.3)[0], atol=1e-5))

    def test_a_hand_that_moves_but_does_not_turn_is_the_old_stroke(self):
        a = grown(cube(), *[((0.01 * i, 0.0, 0.0), 0.0) for i in range(30)])
        self.assertAlmostEqual(enclosed(a) / (0.08 ** 2 * (0.29 + 0.08)), 1.0, delta=0.05)

    def test_the_ball_does_not_care_how_the_hand_turns(self):
        steady = clay_volume.ClayVolume("sphere", 0.04, RIGHT, UP)
        spinning = clay_volume.ClayVolume("sphere", 0.04, RIGHT, UP)
        for i in range(10):
            steady.grow((0.01 * i, 0.0, 0.0))
            spinning.grow((0.01 * i, 0.0, 0.0), *turned(i * 0.5))
        steady.settle()
        spinning.settle()
        self.assertAlmostEqual(enclosed(steady.shape()), enclosed(spinning.shape()), places=9)


class StampTests(unittest.TestCase):
    def test_the_frames_blend_stays_orthonormal_and_ends_on_the_target(self):
        first, last = clay_stamps.frame_of(*turned(0.0)), clay_stamps.frame_of(*turned(1.2))
        for t in (0.0, 0.3, 0.7, 1.0):
            frame = clay_stamps.blend(first, last, t)
            self.assertTrue(np.allclose(np.array(frame) @ np.array(frame).T, np.eye(3), atol=1e-5))
        self.assertTrue(np.allclose(clay_stamps.blend(first, last, 1.0)[0], last[0], atol=1e-6))

    def test_a_pose_that_is_not_unit_or_not_square_is_made_orthonormal(self):
        frame = clay_stamps.frame_of((2.0, 0.1, 0.0), (0.5, 3.0, 0.0))
        self.assertTrue(np.allclose(np.array(frame) @ np.array(frame).T, np.eye(3), atol=1e-5))
        self.assertGreater(float(frame[0][0]), 0.99)

    def test_the_turn_is_the_angle_of_the_relative_rotation(self):
        first, last = clay_stamps.frame_of(*turned(0.0)), clay_stamps.frame_of(*turned(1.2))
        self.assertAlmostEqual(clay_stamps.turn(first, last), 1.2, places=5)
        self.assertAlmostEqual(clay_stamps.turn(first, first), 0.0, places=6)

    def test_the_stamps_are_capped_so_one_frame_stays_cheap(self):
        a, b = np.zeros(3, np.float32), np.array([500.0, 0.0, 0.0], np.float32)
        first, last = clay_stamps.frame_of(*turned(0.0)), clay_stamps.frame_of(*turned(3.0))
        self.assertEqual(len(clay_stamps.stamps(a, b, first, last, 8.0)), clay_stamps.MAX_STAMPS)

    def test_the_stamps_count_follows_the_turn_when_the_hand_stays(self):
        a = np.zeros(3, np.float32)
        first, last = clay_stamps.frame_of(*turned(0.0)), clay_stamps.frame_of(*turned(math.pi / 2.0))
        count = len(clay_stamps.stamps(a, a, first, last, 8.0))
        self.assertAlmostEqual(count, math.ceil(math.pi / 2.0 * 8.0 * clay_stamps.REACH), delta=1)
        self.assertEqual(len(clay_stamps.stamps(a, a, first, first, 8.0)), 1)


if __name__ == "__main__":
    bl.register()
    unittest.main()
