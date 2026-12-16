import unittest

import bl
import numpy as np
from volumekit import stroke

from vrmodeler.blender import clay_sample, clay_volume


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.ball = stroke("sphere", 0.05, [(0.0, 0.0, 0.0)], pump=False)
        self.voxel = 0.05 / clay_volume.DIVISIONS

    def test_the_distance_is_the_exact_one_inside_and_around_the_ball(self):
        xs = np.array([0.011, 0.02, 0.037, 0.05, 0.057, 0.066])
        points = np.stack([xs, np.zeros(6), np.zeros(6)], axis=1)
        depth, slope = clay_sample.sample(self.ball.tiles, self.voxel, points)
        expected = np.clip((xs - 0.05) / self.voxel, -9.0, 3.0)
        self.assertTrue(np.allclose(depth, expected, atol=0.06), (depth, expected))
        self.assertTrue(np.all(slope[:, 0] > 0.9))

    def test_the_depth_is_kept_all_the_way_to_the_centre(self):
        depth, _ = clay_sample.sample(self.ball.tiles, self.voxel, np.array([[0.0021, 0.0, 0.0]]))
        self.assertLess(float(depth[0]), -7.0)

    def test_a_tile_border_does_not_show_in_the_distance(self):
        xs = np.linspace(-0.045, 0.045, 91)
        points = np.stack([xs, np.full(91, 0.013), np.full(91, 0.007)], axis=1)
        depth, _ = clay_sample.sample(self.ball.tiles, self.voxel, points)
        assert_close = np.abs(np.diff(depth)) < 0.5
        self.assertTrue(bool(assert_close.all()))

    def test_far_from_everything_is_outside_with_no_slope(self):
        depth, slope = clay_sample.sample(self.ball.tiles, self.voxel, np.array([[1.0, -2.0, 3.0]]))
        self.assertEqual(float(depth[0]), 3.0)
        self.assertEqual(float(np.abs(slope).sum()), 0.0)

    def test_the_gradient_points_out_of_the_ball(self):
        rng = np.random.default_rng(3)
        direction = rng.normal(size=(40, 3))
        direction /= np.linalg.norm(direction, axis=1)[:, None]
        points = direction * 0.04
        _, slope = clay_sample.sample(self.ball.tiles, self.voxel, points)
        slope /= np.linalg.norm(slope, axis=1)[:, None]
        self.assertTrue(np.all(np.sum(slope * direction, axis=1) > 0.97))


if __name__ == "__main__":
    bl.register()
    unittest.main()
