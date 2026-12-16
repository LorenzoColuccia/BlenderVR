import math
import unittest

import bl
import numpy as np
from shapekit import sculpt_target

from vrmodeler.blender import clay_object, clay_stamps
from vrmodeler.blender.clay_solid import Solid
from vrmodeler.blender.clay_volume import PAD

VOXEL = 0.02
RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
SPHERE = 4.0 / 3.0 * math.pi * 0.5 ** 3


def enclosed(shape):
    vertices = np.asarray(shape["vertices"], dtype=np.float64)
    a, b, c = (vertices[np.asarray(shape["faces"])[:, i]] for i in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def stamp(solid, kind, radius, sign, points, right=RIGHT, up=UP):
    solid.begin(kind, radius, right, up, sign)
    for point in points:
        solid.grow(point, right, up)
    solid.settle()


class SolidBase(unittest.TestCase):
    def setUp(self):
        clay_object.forget()
        self.solid = clay_object.convert(sculpt_target(5), VOXEL)
        self.base = self.volume()

    def volume(self):
        return enclosed(self.solid.shape())


class FreshTests(SolidBase):
    def test_a_new_solid_is_meshed_everywhere_and_close_to_the_ball_it_came_from(self):
        self.assertFalse(self.solid.dirty)
        self.assertFalse(self.solid.changed)
        self.assertAlmostEqual(self.volume() / SPHERE, 1.0, delta=0.03)

    def test_the_shape_is_one_closed_surface(self):
        shape = self.solid.shape()
        edges = np.sort(np.concatenate([shape["faces"][:, [0, 1]], shape["faces"][:, [1, 2]],
                                        shape["faces"][:, [2, 0]]]), axis=1)
        _, counts = np.unique(edges, axis=0, return_counts=True)
        self.assertTrue(np.all(counts == 2))

    def test_a_blank_tile_is_deep_inside_or_far_outside_by_the_inside_set(self):
        inner = next(iter(self.solid.inside))
        self.assertEqual(float(self.solid.blank(inner).max()), -clay_stamps.BAND)
        self.assertEqual(float(self.solid.blank((99, 99, 99)).min()), clay_stamps.BAND)
        self.assertEqual(self.solid.blank(inner).shape, (PAD, PAD, PAD))


class AddTests(SolidBase):
    def test_a_ball_on_the_surface_adds_about_half_a_ball(self):
        stamp(self.solid, "sphere", 0.1, "add", [(0.5, 0.0, 0.0)])
        added = self.volume() - self.base
        self.assertAlmostEqual(added / (4.0 / 3.0 * math.pi * 0.1 ** 3 / 2.0), 1.0, delta=0.25)
        self.assertTrue(self.solid.changed)
        self.assertFalse(self.solid.dirty)

    def test_a_ball_deep_inside_changes_nothing_and_marks_no_tile(self):
        before = self.volume()
        stamp(self.solid, "sphere", 0.1, "add", [(0.0, 0.0, 0.0)])
        self.assertFalse(self.solid.changed)
        self.assertEqual(self.volume(), before)

    def test_a_stroke_adds_along_its_path(self):
        stamp(self.solid, "sphere", 0.08, "add", [(0.5, y, 0.0) for y in np.linspace(-0.2, 0.2, 9)])
        added = self.volume() - self.base
        self.assertGreater(added, 0.005)
        self.assertLess(added, 0.0102)


class SubtractTests(SolidBase):
    def test_a_ball_inside_leaves_a_cavity_of_its_own_volume(self):
        stamp(self.solid, "sphere", 0.1, "subtract", [(0.0, 0.0, 0.0)])
        removed = self.base - self.volume()
        self.assertAlmostEqual(removed / (4.0 / 3.0 * math.pi * 0.1 ** 3), 1.0, delta=0.1)

    def test_a_cube_cavity_has_the_volume_of_the_cube_whatever_its_turn(self):
        for angle in (0.0, 0.6):
            self.setUp()
            right, up = (math.cos(angle), math.sin(angle), 0.0), (-math.sin(angle), math.cos(angle), 0.0)
            stamp(self.solid, "cube", 0.1, "subtract", [(0.0, 0.0, 0.0)], right, up)
            self.assertAlmostEqual((self.base - self.volume()) / 0.2 ** 3, 1.0, delta=0.1, msg=angle)

    def test_a_cut_through_the_surface_takes_a_cap_away(self):
        stamp(self.solid, "sphere", 0.1, "subtract", [(0.5, 0.0, 0.0)])
        removed = self.base - self.volume()
        self.assertAlmostEqual(removed / (4.0 / 3.0 * math.pi * 0.1 ** 3 / 2.0), 1.0, delta=0.25)

    def test_adding_back_what_was_cut_gives_the_ball_again(self):
        stamp(self.solid, "sphere", 0.1, "subtract", [(0.5, 0.0, 0.0)])
        stamp(self.solid, "sphere", 0.1, "add", [(0.5, 0.0, 0.0)])
        self.assertGreater(self.volume() / self.base, 0.99)
        self.assertLess(self.volume() / self.base, 1.02)

    def test_a_cut_far_outside_changes_nothing(self):
        stamp(self.solid, "sphere", 0.1, "subtract", [(1.0, 0.0, 0.0)])
        self.assertFalse(self.solid.changed)

    def test_a_sweep_of_cuts_takes_a_slab_through_the_whole_ball(self):
        stamp(self.solid, "sphere", 0.1, "subtract", [(x, y, 0.0) for x in np.linspace(-0.6, 0.6, 13)
                                                      for y in np.linspace(-0.6, 0.6, 13)])
        self.assertGreater(self.volume() / self.base, 0.6)
        self.assertLess(self.volume() / self.base, 0.8)


class MergeTests(unittest.TestCase):
    def solid(self, add):
        found = Solid.__new__(Solid)
        found.add, found.changed = add, False
        return found

    def test_union_is_the_smaller_value_and_a_deep_change_is_not_news(self):
        solid = self.solid(True)
        old, new = np.full((3, 3, 3), -3.0, np.float32), np.full((3, 3, 3), -9.0, np.float32)
        self.assertFalse(solid.merge(old, new))
        self.assertEqual(float(old.max()), -9.0)
        self.assertFalse(solid.changed)
        old = np.full((3, 3, 3), 2.0, np.float32)
        self.assertTrue(solid.merge(old, np.full((3, 3, 3), 1.0, np.float32)))
        self.assertTrue(solid.changed)

    def test_subtraction_is_the_larger_of_old_and_minus_new_and_never_passes_the_band(self):
        solid = self.solid(False)
        old = np.full((3, 3, 3), -1.0, np.float32)
        self.assertTrue(solid.merge(old, np.full((3, 3, 3), -9.0, np.float32)))
        self.assertEqual(float(old.max()), clay_stamps.BAND)
        old = np.full((3, 3, 3), -1.0, np.float32)
        self.assertFalse(solid.merge(old, np.full((3, 3, 3), 3.0, np.float32)))
        self.assertEqual(float(old.max()), -1.0)


if __name__ == "__main__":
    bl.register()
    unittest.main()
