import unittest
from unittest import mock

import numpy as np
from bl import bpy

from vrmodeler.blender import deform_ops, surface
from vrmodeler.blender.scene import BlenderScene

TOP = (0.0, 0.0, 1.0)


def sphere(location=(0.0, 0.0, 0.0), scale=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=location)
    obj = bpy.context.active_object
    obj.scale = (scale, scale, scale)
    bpy.ops.object.mode_set(mode="SCULPT")
    return obj


def points(obj):
    mesh = obj.data
    found = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.attributes["position"].data.foreach_get("vector", found)
    return found.reshape(-1, 3)


def add(base, offset):
    return tuple(a + b for a, b in zip(base, offset))


class DeformTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.before = points(self.obj)

    def moved(self):
        return points(self.obj) - self.before

    def test_the_probe_counts_the_vertices_inside_the_sphere(self):
        distance = np.linalg.norm(self.before - np.array(TOP), axis=1)
        self.assertEqual(deform_ops.probe(TOP, 0.3), int(np.count_nonzero(distance < 0.3)))
        self.assertGreater(deform_ops.probe(TOP, 0.3), 5)
        self.assertEqual(deform_ops.probe((0.0, 0.0, 3.0), 0.3), 0)

    def test_the_geometry_follows_the_sphere_with_a_smooth_falloff(self):
        count = deform_ops.begin(TOP, 0.3, 1.0)
        found = deform_ops.probe(TOP, 0.3)
        self.assertTrue(0.9 * found <= count <= found)
        self.assertTrue(deform_ops.move(add(TOP, (0.0, 0.0, 0.2))))
        shift = self.moved()
        distance = np.linalg.norm(self.before - np.array(TOP), axis=1)
        pole = int(np.argmax(self.before[:, 2]))
        np.testing.assert_allclose(shift[pole], (0.0, 0.0, 0.2), atol=1e-6)
        outside = distance >= 0.3
        self.assertFalse(np.any(shift[outside]))
        free = 1.0 - np.clip(distance / 0.3, 0.0, 1.0)
        expected = free * free * (3.0 - 2.0 * free) * 0.2
        np.testing.assert_allclose(shift[~outside][:, 2], expected[~outside], atol=1e-6)
        np.testing.assert_allclose(shift[:, :2], 0.0, atol=1e-6)

    def test_the_strength_scales_what_follows(self):
        deform_ops.begin(TOP, 0.3, 0.5)
        deform_ops.move(add(TOP, (0.2, 0.0, 0.0)))
        pole = int(np.argmax(self.before[:, 2]))
        np.testing.assert_allclose(self.moved()[pole], (0.1, 0.0, 0.0), atol=1e-6)

    def test_moving_again_starts_from_the_original_geometry(self):
        deform_ops.begin(TOP, 0.3, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.5)))
        deform_ops.move(add(TOP, (0.0, 0.1, 0.0)))
        pole = int(np.argmax(self.before[:, 2]))
        np.testing.assert_allclose(self.moved()[pole], (0.0, 0.1, 0.0), atol=1e-6)

    def test_an_empty_sphere_grabs_nothing(self):
        self.assertEqual(deform_ops.begin((0.0, 0.0, 3.0), 0.3, 1.0), 0)
        self.assertIsNone(deform_ops.STATE["stroke"])

    def test_the_mask_keeps_vertices_in_place(self):
        mesh = self.obj.data
        mask = mesh.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        values = (self.before[:, 0] > 0.0).astype(np.float32)
        mask.data.foreach_set("value", values)
        deform_ops.begin(TOP, 0.3, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.2)))
        shift = self.moved()
        self.assertFalse(np.any(shift[values > 0.0]))
        self.assertTrue(np.any(shift[values == 0.0]))

    def test_hidden_vertices_are_left_alone(self):
        hide = self.obj.data.attributes.new(".hide_vert", "BOOLEAN", "POINT")
        flags = self.before[:, 1] > 0.0
        hide.data.foreach_set("value", flags)
        deform_ops.begin(TOP, 0.3, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.2)))
        shift = self.moved()
        self.assertFalse(np.any(shift[flags]))
        self.assertTrue(np.any(shift[~flags]))

    def test_symmetry_moves_the_mirrored_side_the_other_way(self):
        self.obj.data.use_mirror_x = True
        spot = (0.6, 0.0, 0.8)
        count = deform_ops.begin(spot, 0.3, 1.0)
        self.assertGreater(count, deform_ops.probe(spot, 0.3) - 1)
        deform_ops.move(add(spot, (0.2, 0.0, 0.0)))
        shift = self.moved()
        mirrored = (-0.6, 0.0, 0.8)
        near = np.argmin(np.linalg.norm(self.before - np.array(mirrored), axis=1))
        original = np.argmin(np.linalg.norm(self.before - np.array(spot), axis=1))
        self.assertGreater(shift[original][0], 0.05)
        self.assertAlmostEqual(float(shift[near][0]), -float(shift[original][0]), places=5)

    def test_the_object_transform_is_taken_into_account(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere(location=(1.0, 2.0, 0.0), scale=2.0)
        self.obj.rotation_euler = (0.0, 1.5707963, 0.0)
        bpy.context.view_layer.update()
        self.before = points(self.obj)
        world = self.obj.matrix_world
        pole = int(np.argmax(self.before[:, 2]))
        start = tuple(world @ self.obj.data.vertices[pole].co)
        count = deform_ops.begin(start, 0.5, 1.0)
        self.assertGreater(count, 3)
        deform_ops.move(add(start, (0.3, 0.0, 0.0)))
        after = tuple(world @ self.obj.data.vertices[pole].co)
        for got, want in zip(after, add(start, (0.3, 0.0, 0.0))):
            self.assertAlmostEqual(got, want, places=4)

    def test_a_mesh_with_shape_keys_is_refused(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.obj.shape_key_add(name="Basis")
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertEqual(deform_ops.probe(TOP, 0.3), 0)
        self.assertEqual(deform_ops.begin(TOP, 0.3, 1.0), 0)
        self.assertEqual(deform_ops.why(), "Deform needs a mesh without shape keys")

    def test_an_empty_sphere_and_a_fully_masked_one_give_different_reasons(self):
        self.assertEqual(deform_ops.begin((0.0, 0.0, 3.0), 0.3, 1.0), 0)
        self.assertIsNone(deform_ops.why())
        mask = self.obj.data.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        mask.data.foreach_set("value", np.ones(len(self.obj.data.vertices), dtype=np.float32))
        self.assertEqual(deform_ops.begin(TOP, 0.3, 1.0), 0)
        self.assertEqual(deform_ops.why(), "Everything inside the sphere is masked or hidden")
        self.assertIsNone(deform_ops.STATE["stroke"])

    def test_it_only_works_in_sculpt_mode(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertEqual(deform_ops.probe(TOP, 0.3), 0)
        self.assertEqual(deform_ops.begin(TOP, 0.3, 1.0), 0)
        self.assertFalse(deform_ops.move(TOP))

    def test_ending_reports_the_change_and_marks_the_surface(self):
        before = surface.STATE["version"]
        count = deform_ops.begin(TOP, 0.3, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.1)))
        done, text, steps = deform_ops.end()
        self.assertEqual((done, text, steps), (True, f"Deformed {count} vertices", 0))
        self.assertEqual(surface.STATE["version"], before + 1)
        self.assertIsNone(deform_ops.STATE["stroke"])
        self.assertEqual(deform_ops.end(), (False, None, 0))

    def test_a_press_without_movement_changes_nothing(self):
        deform_ops.begin(TOP, 0.3, 1.0)
        self.assertEqual(deform_ops.end(), (False, None, 0))
        self.assertFalse(np.any(self.moved()))

    def test_the_evaluated_object_shows_the_deformation(self):
        deform_ops.begin(TOP, 0.4, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.5)))
        bpy.context.view_layer.update()
        evaluated = self.obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        self.assertAlmostEqual(evaluated.dimensions[2], 2.5, places=3)

    def test_the_scene_hands_the_calls_to_the_module(self):
        scene = BlenderScene.__new__(BlenderScene)
        calls = (("deform_probe", (TOP, 0.3), "probe", 4), ("deform_begin", (TOP, 0.3, 1.0, "smooth", False), "begin", 4),
                 ("deform_move", (TOP, (1.0, 0.0, 0.0, 0.0)), "move", True), ("deform_end", (), "end", (True, None, 1)))
        for method, args, name, result in calls:
            with mock.patch.object(deform_ops, name, return_value=result) as inner:
                self.assertEqual(getattr(scene, method)(*args), result)
            inner.assert_called_once_with(*args)

    def test_the_falloff_is_one_at_the_centre_zero_at_the_edge_and_falling(self):
        values = deform_ops.falloff(np.linspace(0.0, 0.3, 31), 0.3)
        self.assertAlmostEqual(float(values[0]), 1.0)
        self.assertAlmostEqual(float(values[-1]), 0.0)
        self.assertTrue(np.all(np.diff(values) <= 1e-9))
        self.assertAlmostEqual(float(deform_ops.falloff(np.array([0.15]), 0.3)[0]), 0.5)


if __name__ == "__main__":
    unittest.main()
