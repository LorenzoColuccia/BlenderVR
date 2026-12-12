import math
import unittest

import bl
import numpy as np
from volumekit import RIGHT, UP, edge_uses, enclosed, line, stroke

from vrmodeler.blender import clay_nets, clay_stamps, clay_volume


class SurfaceTests(unittest.TestCase):
    def test_a_ball_is_a_closed_outward_surface_of_the_right_size(self):
        volume = stroke("sphere", 0.05, [(0.0, 0.0, 0.0)])
        shape = volume.shape()
        self.assertEqual(set(edge_uses(shape)), {2})
        self.assertAlmostEqual(enclosed(shape) / (4.0 / 3.0 * math.pi * 0.05 ** 3), 1.0, delta=0.04)

    def test_a_stroke_is_a_closed_capsule_of_the_right_volume_and_reach(self):
        volume = stroke("sphere", 0.05, line(40, 0.01))
        shape = volume.shape()
        self.assertEqual(set(edge_uses(shape)), {2})
        expected = math.pi * 0.05 ** 2 * 0.39 + 4.0 / 3.0 * math.pi * 0.05 ** 3
        self.assertAlmostEqual(enclosed(shape) / expected, 1.0, delta=0.04)
        xs = shape["vertices"][:, 0]
        voxel = 0.05 / clay_volume.DIVISIONS
        self.assertAlmostEqual(float(xs.min()), -0.05, delta=voxel)
        self.assertAlmostEqual(float(xs.max()), 0.39 + 0.05, delta=voxel)

    def test_a_cube_stroke_is_a_closed_box_of_the_right_volume(self):
        volume = stroke("cube", 0.04, line(30, 0.01))
        shape = volume.shape()
        self.assertEqual(set(edge_uses(shape)), {2})
        self.assertAlmostEqual(enclosed(shape) / (0.08 ** 2 * (0.29 + 0.08)), 1.0, delta=0.05)

    def test_a_winding_stroke_stays_closed_and_outward(self):
        points = [(0.03 * math.cos(i * 0.2) + i * 0.004, 0.03 * math.sin(i * 0.2), 0.02 * math.sin(i * 0.1))
                  for i in range(120)]
        shape = stroke("sphere", 0.02, points).shape()
        self.assertGreater(enclosed(shape), 0.0)
        self.assertGreater(len(shape["faces"]), 1000)
        self.assertLess(float((edge_uses(shape) > 2).sum()), 0.001 * len(shape["faces"]))

    def test_the_normals_point_away_from_the_inside(self):
        volume = stroke("sphere", 0.05, [(0.0, 0.0, 0.0)])
        position, normal = volume.surface()
        self.assertTrue(np.all(np.sum(position * normal, axis=1) > 0.0))
        self.assertTrue(np.allclose(np.linalg.norm(normal, axis=1), 1.0, atol=1e-4))
        self.assertEqual(len(position) % 3, 0)

    def test_an_empty_volume_has_nothing_to_show_or_lay(self):
        volume = clay_volume.ClayVolume("sphere", 0.05, RIGHT, UP)
        self.assertTrue(volume.empty())
        volume.settle()
        self.assertEqual(len(volume.surface()[0]), 0)
        self.assertEqual(len(volume.shape()["faces"]), 0)


class FrameTests(unittest.TestCase):
    def test_the_cube_keeps_the_orientation_it_had_at_the_press(self):
        volume = clay_volume.ClayVolume("cube", 0.03, RIGHT, UP)
        before = [axis.copy() for axis in volume.frame]
        for i in range(30):
            volume.grow((0.01 * i, 0.01 * i, 0.0))
        for axis, was in zip(volume.frame, before):
            self.assertTrue(np.array_equal(axis, was))
        self.assertTrue(np.allclose(np.array(volume.frame) @ np.array(volume.frame).T, np.eye(3)))

    def test_the_ball_and_the_cube_stamps_agree_on_where_the_surface_is(self):
        low = np.array([-12, -12, -12])
        high = np.array([12, 12, 12])
        ball = clay_stamps.capsule(low, high, np.zeros(3, np.float32), np.zeros(3, np.float32), 6.0)
        box = clay_stamps.cube(low, high, np.zeros(3, np.float32),
                               [np.array(a, np.float32) for a in np.eye(3)], 6.0)
        self.assertAlmostEqual(float(ball[12, 12, 12 - 6]), 0.0, places=5)
        self.assertAlmostEqual(float(box[12, 12, 12 - 6]), 0.0, places=5)
        self.assertLess(float(box[12 + 5, 12 + 5, 12 + 5]), 0.0)
        self.assertGreater(float(ball[12 + 5, 12 + 5, 12 + 5]), 0.0)

    def test_the_corner_of_a_cell_with_no_surface_makes_no_vertex(self):
        grid = np.full((1, 4, 4, 4), 1.0, dtype=np.float32)
        found, quad, _ = clay_nets.mesh(grid)
        self.assertEqual((len(found["cell"]), len(quad)), (0, 0))


if __name__ == "__main__":
    bl.register()
    unittest.main()
