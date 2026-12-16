import unittest
from itertools import pairwise
from unittest import mock

import bl
import numpy as np
from bl import bpy
from mathutils import Vector
from shapekit import counts, sculpt_target
from volumekit import RIGHT, UP

from vrmodeler.blender import clay_carve, clay_sample, clay_volume, shape_ops
from vrmodeler.blender.scene import BlenderScene

TIP = (0.0, 0.0, 0.5)
RADIUS = 0.1


def carved(obj, kind="sphere"):
    return clay_carve.CarvedVolume(kind, RADIUS, RIGHT, UP, obj)


def reach(positions, tip):
    return np.linalg.norm(positions - np.array(tip, dtype=np.float32), axis=1)


class CarveTests(unittest.TestCase):
    def setUp(self):
        bl.register()
        self.addCleanup(bl.unregister)
        self.obj = sculpt_target()
        self.rest = clay_carve.read(self.obj.data)

    def now(self):
        return clay_carve.read(self.obj.data)

    def test_the_vertices_inside_the_cutter_sit_on_its_surface_and_the_rest_stay(self):
        volume = carved(self.obj)
        volume.grow(TIP)
        now, distance = self.now(), reach(self.rest, TIP)
        voxel = RADIUS / clay_volume.DIVISIONS
        inside, outside = distance < RADIUS - voxel, distance > RADIUS + voxel
        self.assertGreater(int(inside.sum()), 20)
        self.assertTrue(np.all(np.abs(reach(now[inside], TIP) - RADIUS) < 0.5 * voxel))
        self.assertTrue(np.array_equal(now[outside], self.rest[outside]))
        self.assertEqual(counts(self.obj), (len(self.rest), len(self.obj.data.polygons)))

    def test_the_hole_deepens_and_widens_as_the_cutter_moves(self):
        volume = carved(self.obj)
        sizes = []
        for i in range(8):
            volume.grow((0.03 * i, 0.0, 0.5))
            sizes.append(int(np.any(self.now() != self.rest, axis=1).sum()))
        self.assertTrue(all(b >= a for a, b in pairwise(sizes)), sizes)
        self.assertGreater(sizes[-1], 1.5 * sizes[0])

    def test_the_stroke_in_pieces_gives_what_one_full_pass_over_the_mesh_gives(self):
        volume = carved(self.obj)
        for i in range(10):
            volume.grow((0.025 * i - 0.1, 0.02 * (i % 3), 0.49))
        spot = volume.world.copy()
        for _ in range(clay_carve.PASSES):
            depth, slope = clay_sample.sample(volume.tiles, volume.voxel, spot)
            size = np.maximum(np.linalg.norm(slope, axis=1), clay_carve.TINY)
            push = (depth < 0.0) & (size > clay_carve.TINY)
            spot[push] -= (depth[push] / size[push])[:, None] * slope[push] * volume.voxel
        inside = clay_sample.sample(volume.tiles, volume.voxel, volume.world)[0] < 0.0
        reference = (spot @ volume.back.T + volume.origin).astype(np.float32)
        gap = np.linalg.norm(self.now()[inside] - reference[inside], axis=1)
        self.assertLess(float(gap.max()), 0.5 * volume.voxel)
        self.assertTrue(np.array_equal(self.now()[~inside], self.rest[~inside]))

    def test_release_puts_every_vertex_back_exactly_and_twice_is_harmless(self):
        volume = carved(self.obj)
        for i in range(6):
            volume.grow((0.02 * i, 0.0, 0.5))
        self.assertFalse(np.array_equal(self.now(), self.rest))
        volume.release()
        self.assertTrue(np.array_equal(self.now(), self.rest))
        self.assertFalse(volume.moved)
        volume.release()
        self.assertTrue(np.array_equal(self.now(), self.rest))

    def test_nothing_is_drawn_for_a_cutter_and_it_still_has_a_shape_for_the_boolean(self):
        volume = carved(self.obj)
        for i in range(6):
            volume.grow((0.02 * i, 0.0, 0.5))
            volume.pump((0.02 * i, 0.0, 0.5))
        volume.release()
        volume.settle()
        self.assertFalse(volume.drawn)
        self.assertGreater(len(volume.shape()["faces"]), 100)

    def test_the_cutter_is_meshed_only_now_and_then_and_settling_finishes_the_job(self):
        volume = carved(self.obj)
        for i in range(clay_carve.SPACE - 1):
            tip = (0.03 * i, 0.0, 0.5)
            volume.grow(tip)
            volume.pump(tip)
        self.assertGreater(len(volume.dirty), 0)
        volume.settle()
        self.assertEqual(len(volume.dirty), 0)
        self.assertGreater(volume.count, 0)

    def test_the_first_frames_of_a_cutter_are_not_meshed_so_a_frame_stays_cheap(self):
        volume = carved(self.obj)
        volume.grow(TIP)
        volume.pump(TIP)
        self.assertEqual(volume.count, 0)
        for _ in range(clay_carve.SPACE - 1):
            volume.pump(TIP)
        self.assertGreater(volume.count, 0)

    def test_a_vertex_moved_earlier_is_a_candidate_when_a_stamp_reaches_where_it_is_now(self):
        volume = carved(self.obj)
        volume.grow(TIP)
        far = int(np.argmin(volume.world[:, 2]))
        volume.pushed = np.array([far])
        volume.where[far] = (volume.fresh[0] + 4) * volume.voxel
        self.assertIn(far, volume.candidates())
        volume.where[far] = (volume.fresh[1] + 40) * volume.voxel
        self.assertNotIn(far, volume.candidates())

    def test_a_cutter_far_from_the_object_moves_nothing(self):
        volume = carved(self.obj)
        volume.grow((3.0, 3.0, 3.0))
        self.assertFalse(volume.moved)
        self.assertTrue(np.array_equal(self.now(), self.rest))

    def test_a_vertex_pushed_out_is_pushed_again_when_a_later_stamp_reaches_it(self):
        volume = carved(self.obj)
        volume.grow((0.0, 0.0, 0.5))
        first = self.now().copy()
        volume.grow((0.0, 0.0, 0.62))
        self.assertTrue(np.any(self.now() != first))
        spot = self.now() @ volume.linear.T + volume.offset
        depth = clay_sample.sample(volume.tiles, volume.voxel, spot[volume.pushed])[0]
        self.assertGreater(float(depth.min()), -0.6)

    def test_a_moved_turned_and_scaled_object_is_carved_where_the_cutter_is_in_the_world(self):
        self.obj.location = (0.3, -0.2, 0.1)
        self.obj.rotation_euler = (0.4, 0.3, 0.7)
        self.obj.scale = (1.0, 2.0, 1.0)
        bpy.context.view_layer.update()
        rest = clay_carve.read(self.obj.data)
        volume = carved(self.obj)
        tip = np.array(self.obj.matrix_world @ Vector((0.0, 0.0, 0.5)))
        volume.grow(tuple(tip))
        now = clay_carve.read(self.obj.data)
        moved = np.any(now != rest, axis=1)
        self.assertGreater(int(moved.sum()), 10)
        world = now[moved] @ volume.linear.T + volume.offset
        voxel = RADIUS / clay_volume.DIVISIONS
        self.assertTrue(np.all(np.abs(reach(world, tip) - RADIUS) < 0.6 * voxel))


class SceneTests(unittest.TestCase):
    def setUp(self):
        bl.register()
        self.addCleanup(bl.unregister)
        self.obj = sculpt_target()
        self.scene = BlenderScene()

    def test_an_add_stroke_gets_the_drawn_volume_and_a_subtract_the_carving_one(self):
        add = self.scene.clay_volume("sphere", RADIUS, RIGHT, UP, "add")
        cut = self.scene.clay_volume("sphere", RADIUS, RIGHT, UP, "subtract")
        self.assertTrue(add.drawn)
        self.assertFalse(cut.drawn)
        self.assertIsInstance(cut, clay_carve.CarvedVolume)

    def test_an_object_the_boolean_would_refuse_gets_no_cutter(self):
        with mock.patch.object(shape_ops, "open_edges", return_value=4):
            self.assertIsNone(self.scene.clay_volume("sphere", RADIUS, RIGHT, UP, "subtract"))
        with mock.patch.object(shape_ops, "blocked", return_value="Shape keys are not supported"):
            self.assertIsNone(self.scene.clay_volume("sphere", RADIUS, RIGHT, UP, "subtract"))

    def test_without_an_object_in_sculpt_mode_there_is_no_cutter(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertIsNone(self.scene.clay_volume("sphere", RADIUS, RIGHT, UP, "subtract"))


if __name__ == "__main__":
    bl.register()
    unittest.main()
