import math
import unittest
from unittest import mock

import bl
import numpy as np
from volumekit import RIGHT, UP, line, stroke, tris

from vrmodeler.blender import clay_volume


class GrowthTests(unittest.TestCase):
    def test_meshing_a_bit_at_a_time_gives_the_same_surface_as_meshing_it_all_at_the_end(self):
        points = [(0.012 * i, 0.02 * math.sin(i * 0.3), 0.015 * math.cos(i * 0.21)) for i in range(60)]
        live = stroke("sphere", 0.04, points, pump=True)
        late = stroke("sphere", 0.04, points, pump=False)
        full = stroke("sphere", 0.04, points, pump=False)
        full.dirty = set(full.tiles)
        full.settle()
        self.assertEqual(tris(live), tris(full))
        self.assertEqual(tris(late), tris(full))

    def test_the_same_holds_for_a_cube_swept_along_a_curve(self):
        points = [(0.01 * i, 0.012 * i * i / 30.0, 0.0) for i in range(45)]
        live = stroke("cube", 0.03, points, pump=True)
        full = stroke("cube", 0.03, points, pump=False)
        full.dirty = set(full.tiles)
        full.settle()
        self.assertEqual(tris(live), tris(full))

    def test_a_surface_swallowed_by_the_stroke_leaves_the_picture(self):
        radius = 0.05
        volume = stroke("sphere", radius, [(0.0, 0.025, 0.025), (0.39, 0.025, 0.025)])
        position = volume.surface()[0]
        axis = np.array([0.025, 0.025])
        away = np.linalg.norm(position[:, 1:] - axis, axis=1)
        inside = (position[:, 0] > 0.0) & (position[:, 0] < 0.39)
        self.assertGreater(int(inside.sum()), 1000)
        self.assertGreater(float(away[inside].min()), radius - 2.0 * radius / clay_volume.DIVISIONS)

    def test_a_tiny_move_changes_nothing(self):
        volume = stroke("sphere", 0.05, [(0.0, 0.0, 0.0)])
        version = volume.version
        volume.grow((1e-6, 0.0, 0.0))
        self.assertEqual((volume.version, len(volume.dirty)), (version, 0))

    def test_only_the_new_part_of_the_surface_is_meshed_again(self):
        volume = stroke("sphere", 0.05, line(30, 0.01))
        volume.grow((0.30, 0.0, 0.0))
        self.assertLess(len(volume.dirty), len(volume.tiles) // 4)

    def test_a_small_budget_leaves_a_backlog_that_the_next_frames_finish(self):
        volume = clay_volume.ClayVolume("sphere", 0.05, RIGHT, UP)
        volume.grow((0.0, 0.0, 0.0))
        total = len(volume.dirty)
        self.assertGreater(total, clay_volume.BATCH)
        left = volume.pump((0.0, 0.0, 0.0), 0.0)
        self.assertEqual(left, total - clay_volume.BATCH)
        while left:
            left = volume.pump((0.0, 0.0, 0.0), 0.0)
        self.assertEqual(len(volume.dirty), 0)
        self.assertGreater(len(volume.surface()[0]), 0)

    def test_the_tiles_near_the_hand_are_meshed_first(self):
        volume = clay_volume.ClayVolume("sphere", 0.05, RIGHT, UP)
        for point in line(30, 0.02):
            volume.grow(point)
        volume.pump((0.58, 0.0, 0.0), 0.0)
        voxel = 0.05 / clay_volume.DIVISIONS
        done = {key for key in volume.meshes}
        self.assertTrue(done)
        reach = max(key[0] for key in done) * clay_volume.TILE * voxel
        self.assertGreater(reach, 0.4)

    def test_a_long_diagonal_stroke_uses_only_the_tiles_around_its_path(self):
        points = [(0.01 * i, 0.01 * i, 0.01 * i) for i in range(100)]
        volume = stroke("sphere", 0.02, points, pump=False)
        reach = 1.0 / (0.02 / clay_volume.DIVISIONS * clay_volume.TILE)
        self.assertLess(len(volume.tiles), 0.05 * reach ** 3)

    def test_it_counts_its_triangles_and_says_when_it_is_full(self):
        volume = stroke("sphere", 0.05, line(10, 0.01))
        self.assertEqual(volume.count, len(volume.surface()[0]) // 3)
        self.assertFalse(volume.full())
        with mock.patch.object(clay_volume, "MAX_TRIS", volume.count - 1):
            self.assertTrue(volume.full())

    def test_the_shading_is_made_with_the_surface_and_matches_it(self):
        volume = stroke("sphere", 0.05, line(10, 0.01))
        position, color = volume.shaded()
        self.assertEqual((len(position), color.shape), (len(color), (len(color), 4)))
        top = position[:, 2] > 0.04
        bottom = position[:, 2] < -0.04
        self.assertGreater(float(color[top, 0].mean()), float(color[bottom, 0].mean()))

    def test_the_version_changes_only_when_the_picture_does(self):
        volume = clay_volume.ClayVolume("sphere", 0.05, RIGHT, UP)
        self.assertEqual(volume.version, 0)
        volume.grow((0.0, 0.0, 0.0))
        volume.settle()
        first = volume.version
        self.assertGreater(first, 0)
        volume.pump()
        self.assertEqual(volume.version, first)


if __name__ == "__main__":
    bl.register()
    unittest.main()
