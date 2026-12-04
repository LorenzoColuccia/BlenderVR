import math
import unittest
from unittest import mock

import numpy as np
from bl import bpy
from test_deform import TOP, add, points, sphere

from vrmodeler.blender import deform_ops
from vrmodeler.blender.deform_geo import FALLOFFS, falloff
from vrmodeler.blender.scene import BlenderScene


class FalloffKindTests(unittest.TestCase):
    def test_every_kind_is_one_at_the_centre_and_never_rises(self):
        distance = np.linspace(0.0, 0.299, 60)
        for kind in FALLOFFS:
            values = falloff(distance, 0.3, kind)
            self.assertAlmostEqual(float(values[0]), 1.0, msg=kind)
            self.assertTrue(np.all(np.diff(values) <= 1e-9), kind)

    def test_the_shapes_at_half_the_radius(self):
        half = np.array([0.15])
        expected = {"smooth": 0.5, "linear": 0.5, "sharp": 0.25, "round": math.sqrt(0.75), "flat": 1.0}
        for kind, value in expected.items():
            self.assertAlmostEqual(float(falloff(half, 0.3, kind)[0]), value, places=6, msg=kind)

    def test_an_unknown_kind_falls_back_to_smooth(self):
        half = np.array([0.1])
        self.assertEqual(float(falloff(half, 0.3, "nonsense")[0]), float(falloff(half, 0.3)[0]))

    def test_flat_reaches_the_edge_and_the_others_do_not(self):
        edge = np.array([0.2999])
        self.assertGreater(float(falloff(edge, 0.3, "flat")[0]), 0.99)
        for kind in ("smooth", "linear", "sharp"):
            self.assertLess(float(falloff(edge, 0.3, kind)[0]), 0.01, kind)


class DeformPlusTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.before = points(self.obj)

    def shift(self):
        return points(self.obj) - self.before

    def drag(self, start, step, count, kind="smooth", continuous=False):
        deform_ops.begin(start, 0.3, 1.0, kind, continuous)
        spot = start
        for _ in range(count):
            spot = add(spot, step)
            deform_ops.move(spot)
        return spot

    def test_the_chosen_curve_decides_how_far_each_vertex_follows(self):
        for kind in ("linear", "sharp", "round"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            self.obj = sphere()
            self.before = points(self.obj)
            deform_ops.begin(TOP, 0.3, 1.0, kind)
            deform_ops.move(add(TOP, (0.0, 0.0, 0.2)))
            distance = np.linalg.norm(self.before - np.array(TOP), axis=1)
            near = distance < 0.3
            expected = falloff(distance[near], 0.3, kind) * 0.2
            np.testing.assert_allclose(self.shift()[near][:, 2], expected, atol=1e-6, err_msg=kind)
            deform_ops.end()

    def test_flat_moves_everything_inside_by_the_same_amount(self):
        deform_ops.begin(TOP, 0.3, 1.0, "flat")
        deform_ops.move(add(TOP, (0.0, 0.0, 0.2)))
        distance = np.linalg.norm(self.before - np.array(TOP), axis=1)
        moved = self.shift()[distance < 0.3 - 1e-3]
        np.testing.assert_allclose(moved[:, 2], 0.2, atol=1e-6)

    def test_continuous_picks_up_geometry_along_the_way(self):
        deform_ops.begin(TOP, 0.3, 1.0, "smooth", False)
        spot = TOP
        for _ in range(12):
            spot = add(spot, (0.05, 0.0, 0.0))
            deform_ops.move(spot)
        deform_ops.end()
        rigid = self.shift()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.before = points(self.obj)
        self.drag(TOP, (0.05, 0.0, 0.0), 12, continuous=True)
        flowing = self.shift()
        far = np.linalg.norm(self.before - np.array(TOP), axis=1) >= 0.3
        self.assertFalse(np.any(rigid[far]))
        self.assertTrue(np.any(flowing[far]))
        self.assertGreater(int(np.count_nonzero(np.any(flowing, axis=1))),
                           int(np.count_nonzero(np.any(rigid, axis=1))))

    def test_continuous_keeps_the_vertex_under_the_centre_on_the_hand(self):
        end = self.drag(TOP, (0.0, 0.0, 0.05), 6, continuous=True)
        pole = int(np.argmax(self.before[:, 2]))
        np.testing.assert_allclose(points(self.obj)[pole], end, atol=1e-5)

    def test_continuous_counts_every_vertex_it_touched(self):
        started = deform_ops.begin(TOP, 0.3, 1.0, "smooth", True)
        spot = TOP
        for _ in range(10):
            spot = add(spot, (0.06, 0.0, 0.0))
            deform_ops.move(spot)
        done, text, _ = deform_ops.end()
        self.assertTrue(done)
        count = int(text.split()[1])
        self.assertGreater(count, started)
        self.assertEqual(count, int(np.count_nonzero(np.any(self.shift(), axis=1))))

    def test_continuous_with_the_mirror_moves_both_sides_alike(self):
        self.obj.data.use_mirror_x = True
        spot = (0.6, 0.0, 0.8)
        self.drag(spot, (0.0, 0.0, 0.04), 5, continuous=True)
        shift = self.shift()
        right, left = self.before[:, 0] > 0.3, self.before[:, 0] < -0.3
        self.assertGreater(float(shift[right][:, 2].sum()), 0.1)
        self.assertAlmostEqual(float(shift[right][:, 2].sum()), float(shift[left][:, 2].sum()), places=3)

    def test_continuous_respects_the_mask(self):
        mask = self.obj.data.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        mask.data.foreach_set("value", np.ones(len(self.obj.data.vertices), dtype=np.float32))
        self.assertEqual(deform_ops.begin(TOP, 0.3, 1.0, "smooth", True), 0)
        self.assertEqual(deform_ops.why(), deform_ops.ALL_MASKED)

    def test_a_continuous_stroke_is_one_undo_step_and_nothing_if_it_never_moved(self):
        deform_ops.begin(TOP, 0.3, 1.0, "smooth", True)
        self.assertEqual(deform_ops.end(), (False, None, 0))
        self.drag(TOP, (0.0, 0.0, 0.05), 3, continuous=True)
        self.assertEqual(deform_ops.end()[0], True)

    def test_the_pull_direction_is_the_surface_normal_in_the_world(self):
        deform_ops.begin(TOP, 0.3, 1.0)
        pull = deform_ops.pull_direction()
        self.assertAlmostEqual(abs(pull[2]), 1.0, places=2)
        deform_ops.end()
        self.assertIsNone(deform_ops.pull_direction())

    def test_the_pull_direction_also_works_in_a_continuous_grab(self):
        deform_ops.begin(TOP, 0.3, 1.0, "smooth", True)
        pull = deform_ops.pull_direction()
        self.assertAlmostEqual(abs(pull[2]), 1.0, places=2)

    def test_the_pull_direction_follows_a_turned_object(self):
        self.obj.rotation_euler = (0.0, math.pi / 2.0, 0.0)
        bpy.context.view_layer.update()
        deform_ops.begin((1.0, 0.0, 0.0), 0.3, 1.0)
        pull = deform_ops.pull_direction()
        self.assertAlmostEqual(abs(pull[0]), 1.0, places=2)
        self.assertAlmostEqual(math.sqrt(sum(c * c for c in pull)), 1.0, places=5)

    def test_the_scene_hands_the_new_calls_to_the_module(self):
        scene = BlenderScene.__new__(BlenderScene)
        with mock.patch.object(deform_ops, "pull_direction", return_value=(0.0, 0.0, 1.0)) as inner:
            self.assertEqual(scene.deform_pull(), (0.0, 0.0, 1.0))
        inner.assert_called_once_with()
        with mock.patch.object(deform_ops, "begin", return_value=3) as inner:
            self.assertEqual(scene.deform_begin(TOP, 0.3, 1.0, "linear", True), 3)
        inner.assert_called_once_with(TOP, 0.3, 1.0, "linear", True)


if __name__ == "__main__":
    unittest.main()
