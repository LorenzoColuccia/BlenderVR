import types
import unittest
from unittest import mock

import bl
import numpy as np
from shapekit import bare_target
from test_clay_field import disagreements

from vrmodeler.blender import clay_object, clay_repair, clay_stamps

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
VOXEL = 0.02


def bad_edges(shape):
    faces = np.asarray(shape["faces"])
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    return int(np.count_nonzero(np.unique(edges, axis=0, return_counts=True)[1] != 2))


def board(values, axis=2):
    grid = np.full((1, 10, 10, 10), clay_stamps.BAND, dtype=np.float32)
    spots = [(0, 0), (0, 1), (1, 0), (1, 1)]
    for (i, j), value in zip(spots, values):
        index = [4, 4, 4]
        u, v = [a for a in range(3) if a != axis]
        index[u], index[v] = 4 + i, 4 + j
        grid[(0, *index)] = value
    return grid


def strokes(solid, seed, sign):
    rng = np.random.default_rng(seed)
    direction = rng.normal(size=3)
    direction /= np.linalg.norm(direction)
    path = [tuple(direction * 0.5 + rng.normal(size=3) * 0.04 * k) for k in range(6)]
    solid.begin("sphere" if seed % 2 == 0 else "cube", 0.08, RIGHT, UP, sign)
    for point in path:
        solid.grow(point, RIGHT, UP)


class CheckerTests(unittest.TestCase):
    def test_a_face_with_inside_corners_on_one_diagonal_is_found_on_every_axis(self):
        for axis in range(3):
            found = clay_repair.checkers(board([0.7, -0.08, -0.003, 0.2], axis))
            self.assertEqual(sum(len(t) for t, _, _ in found), 1, axis)

    def test_ordinary_faces_are_not_checkers(self):
        for values in ([0.7, -0.08, 0.1, 0.2], [-1.0, -1.0, 1.0, 1.0], [-1.0, 1.0, 1.0, 1.0], [1.0] * 4):
            self.assertEqual(clay_repair.checkers(board(values)), [], values)

    def test_the_corner_nearest_to_zero_is_flipped_or_only_an_inside_one_when_eroding(self):
        values = [0.001, -0.5, -0.4, 0.3]
        (_, _, value), = clay_repair.checkers(board(values))
        self.assertAlmostEqual(float(value[0]), 0.001, places=6)
        (_, _, value), = clay_repair.checkers(board(values), erode=True)
        self.assertAlmostEqual(float(value[0]), -0.4, places=6)

    def test_the_same_point_seen_from_two_tiles_is_flipped_once_with_one_value(self):
        a = board([0.7, -0.08, -0.003, 0.2])
        tiles = {(0, 0, 0): a[0], (1, 0, 0): np.full((10, 10, 10), 3.0, np.float32)}
        tiles[(1, 0, 0)][:2] = a[0][8:]
        spots, values = clay_repair.flips(tiles, set(tiles))
        self.assertEqual(len(spots), 1)
        self.assertAlmostEqual(float(values[0]), clay_repair.EPS, places=6)


class RepairTests(unittest.TestCase):
    def setUp(self):
        clay_object.forget()
        self.obj = bare_target(5)

    def solid(self):
        return clay_object.convert(self.obj, VOXEL)

    def test_without_the_repair_the_strokes_leave_edges_with_four_faces(self):
        total = 0
        for seed in range(6):
            solid = self.solid()
            strokes(solid, seed, "add" if seed % 3 else "subtract")
            solid.settle()
            total += bad_edges(solid.shape())
        self.assertGreater(total, 5)

    def test_with_the_repair_every_surface_is_closed_and_every_tile_still_agrees(self):
        for seed in range(12):
            solid = self.solid()
            strokes(solid, seed, "add" if seed % 3 else "subtract")
            self.assertEqual(clay_repair.repair(solid, solid.dirty), 0)
            solid.settle()
            self.assertEqual(bad_edges(solid.shape()), 0, seed)
            self.assertEqual(disagreements(solid.tiles), [], seed)

    def test_two_strokes_in_a_row_and_a_second_repair_change_nothing_more(self):
        solid = self.solid()
        for seed, sign in ((8, "add"), (0, "subtract"), (10, "add")):
            strokes(solid, seed, sign)
            clay_repair.repair(solid, solid.dirty)
            solid.settle()
        self.assertEqual(bad_edges(solid.shape()), 0)
        before = {key: tile.copy() for key, tile in solid.tiles.items()}
        self.assertEqual(clay_repair.repair(solid), 0)
        self.assertTrue(all(np.array_equal(before[key], tile) for key, tile in solid.tiles.items()))

    def test_a_flip_marks_the_tiles_it_touched_for_a_new_mesh(self):
        solid = self.solid()
        strokes(solid, 0, "subtract")
        solid.settle()
        solid.dirty.clear()
        touched = []
        real = clay_repair.place

        def watch(*args):
            touched.append(real(*args))
            return touched[-1]

        with mock.patch.object(clay_repair, "place", watch):
            clay_repair.repair(solid)
        self.assertTrue(touched)
        self.assertTrue(touched[0] <= solid.dirty)

    def test_the_first_rounds_flip_the_nearest_corner_even_when_it_is_outside(self):
        tile = board([0.001, -0.5, -0.4, 0.3])[0]
        solid = types.SimpleNamespace(tiles={(0, 0, 0): tile}, dirty=set(), blank=lambda key: tile.copy())
        self.assertEqual(clay_repair.repair(solid), 0)
        self.assertAlmostEqual(float(tile[4, 4, 4]), -clay_repair.EPS, places=6)
        self.assertAlmostEqual(float(tile[5, 4, 4]), -0.4, places=6)

    def test_a_fresh_conversion_is_repaired_before_it_is_meshed(self):
        with mock.patch.object(clay_repair, "repair", wraps=clay_repair.repair) as repair:
            solid = self.solid()
        self.assertEqual(repair.call_count, 1)
        self.assertEqual(solid.leftover, 0)
        self.assertEqual(bad_edges(solid.shape()), 0)


if __name__ == "__main__":
    bl.register()
    unittest.main()
