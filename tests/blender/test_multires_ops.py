import unittest
from unittest import mock

import numpy as np
from bl import bpy
from colorkit import sphere

from vrmodeler.blender import mask_ops, multires_ops
from vrmodeler.blender.scene import BlenderScene


def evaluated(obj, read):
    bpy.ops.object.mode_set(mode="OBJECT")
    try:
        bpy.context.view_layer.update()
        return read(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    finally:
        bpy.ops.object.mode_set(mode="SCULPT")


def evaluated_faces(obj):
    return evaluated(obj, lambda mesh: len(mesh.polygons))


def reach(obj):
    def farthest(mesh):
        found = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.attributes["position"].data.foreach_get("vector", found)
        return float(np.linalg.norm(found.reshape(-1, 3), axis=1).max())
    return evaluated(obj, farthest)


class MultiresOpsTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.base = len(self.obj.data.polygons)
        self.loops = len(self.obj.data.loops)

    def levels(self, total):
        for _ in range(total):
            self.assertTrue(multires_ops.subdivide("subdivide")[0])
        return mask_ops.multires_of(self.obj)

    def test_without_a_sculpt_object_everything_says_so(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertIsNone(multires_ops.state())
        self.assertEqual(multires_ops.subdivide("subdivide"), (False, multires_ops.NO_OBJECT, 0))
        self.assertEqual(multires_ops.step("sculpt", 1), (False, multires_ops.NO_OBJECT, 0))

    def test_a_mesh_without_the_modifier_reports_its_faces_and_the_next_level(self):
        self.assertEqual(multires_ops.state(), {"total": 0, "sculpt": 0, "view": 0, "faces": self.base,
                                                "next_faces": self.loops})
        self.assertIsNone(mask_ops.multires_of(self.obj))

    def test_the_first_subdivide_adds_the_modifier_and_sets_every_level(self):
        self.assertEqual(multires_ops.subdivide("subdivide"), (True, None, 1))
        item = mask_ops.multires_of(self.obj)
        self.assertEqual((item.total_levels, item.sculpt_levels, item.render_levels, item.levels),
                         (1, 1, 1, 1))
        self.assertEqual(len(self.obj.data.polygons), self.base)

    def test_the_face_count_matches_what_blender_builds_at_each_level(self):
        for total in (1, 2):
            self.levels(1)
            state = multires_ops.state()
            self.assertEqual(state["total"], total)
            self.assertEqual(state["faces"], evaluated_faces(self.obj))
            self.assertEqual(state["next_faces"], state["faces"] * 4)
        multires_ops.step("sculpt", -1)
        multires_ops.step("view", -1)
        self.assertEqual(multires_ops.state()["faces"], self.loops)
        self.assertEqual(evaluated_faces(self.obj), self.loops)

    def test_keep_shape_stays_on_the_original_surface_while_the_default_shrinks_it(self):
        before = reach(self.obj)
        self.assertTrue(multires_ops.subdivide("keep")[0])
        kept = reach(self.obj)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.assertTrue(multires_ops.subdivide("subdivide")[0])
        self.assertAlmostEqual(kept, before, places=4)
        self.assertLess(reach(self.obj), kept - 1e-4)

    def test_too_many_faces_is_refused_before_touching_anything(self):
        with mock.patch.object(mask_ops, "MAX_FACES", 100):
            done, text, steps = multires_ops.subdivide("subdivide")
        self.assertEqual((done, steps), (False, 0))
        self.assertTrue(text.startswith("Too many faces: about "))
        self.assertIsNone(mask_ops.multires_of(self.obj))

    def test_when_blender_refuses_the_modifier_it_added_is_taken_back(self):
        with mock.patch.object(mask_ops, "run", return_value=False):
            self.assertEqual(multires_ops.subdivide("subdivide"), (False, multires_ops.FAILED, 0))
        self.assertIsNone(mask_ops.multires_of(self.obj))
        self.levels(1)
        with mock.patch.object(mask_ops, "run", return_value=False):
            multires_ops.subdivide("subdivide")
        self.assertEqual(mask_ops.multires_of(self.obj).total_levels, 1)

    def test_an_unknown_kind_does_nothing(self):
        self.assertEqual(multires_ops.subdivide("nonsense")[0], False)
        self.assertIsNone(mask_ops.multires_of(self.obj))

    def test_stepping_moves_one_level_and_keeps_the_other_one(self):
        item = self.levels(3)
        self.assertEqual(multires_ops.step("sculpt", -1), (True, "Sculpt level 2/3", 1))
        self.assertEqual((item.sculpt_levels, item.levels), (2, 3))
        self.assertEqual(multires_ops.step("view", -2), (True, "View level 1/3", 1))
        self.assertEqual((item.sculpt_levels, item.levels), (2, 1))
        self.assertEqual(multires_ops.step("sculpt", 1)[1], "Sculpt level 3/3")

    def test_stepping_past_the_ends_says_so_and_changes_nothing(self):
        item = self.levels(2)
        self.assertEqual(multires_ops.step("sculpt", 1), (False, "Sculpt level is already the top", 0))
        multires_ops.step("view", -5)
        self.assertEqual(multires_ops.step("view", -1), (False, "View level is already the lowest", 0))
        self.assertEqual((item.sculpt_levels, item.levels), (2, 0))

    def test_stepping_without_levels_points_at_subdivide(self):
        self.assertEqual(multires_ops.step("sculpt", 1), (False, multires_ops.NO_LEVELS, 0))
        self.assertEqual(multires_ops.step("render", 1)[0], False)

    def test_the_state_follows_the_levels(self):
        self.levels(2)
        multires_ops.step("sculpt", -1)
        state = multires_ops.state()
        self.assertEqual((state["total"], state["sculpt"], state["view"]), (2, 1, 2))
        self.assertEqual(state["faces"], self.loops)


class ToolGuardTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.assertTrue(multires_ops.subdivide("subdivide")[0])

    def test_voxel_remesh_says_why_it_will_not_run(self):
        self.assertEqual(mask_ops.voxel_remesh(), (False, mask_ops.WITH_MULTIRES))
        self.assertEqual(mask_ops.multires_of(self.obj).total_levels, 1)

    def test_the_shape_the_knife_and_the_booleans_refuse_instead_of_failing_inside_blender(self):
        from shapekit import stamp

        from vrmodeler.blender import boolean_ops, knife_ops, shape_ops
        before = (len(self.obj.data.vertices), len(self.obj.modifiers))
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                         (False, mask_ops.WITH_MULTIRES, 0))
        self.assertEqual(knife_ops.problem(self.obj), mask_ops.WITH_MULTIRES)
        self.assertEqual(boolean_ops.problem(self.obj, True), mask_ops.WITH_MULTIRES)
        self.assertNotEqual(boolean_ops.problem(self.obj, False), mask_ops.WITH_MULTIRES)
        self.assertEqual((len(self.obj.data.vertices), len(self.obj.modifiers)), before)

    def test_deform_is_not_usable_and_says_why(self):
        from vrmodeler.blender import deform_ops
        self.assertFalse(deform_ops.usable(self.obj))
        self.assertEqual(deform_ops.refusal(self.obj), mask_ops.WITH_MULTIRES)

    def test_a_plain_mesh_is_still_fine_for_all_of_them(self):
        from vrmodeler.blender import deform_ops, knife_ops
        bpy.ops.wm.read_factory_settings(use_empty=True)
        plain = sphere()
        self.assertTrue(deform_ops.usable(plain))
        self.assertNotEqual(knife_ops.problem(plain), mask_ops.WITH_MULTIRES)


class SceneTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.scene = BlenderScene()

    def test_the_panel_state_has_multires_in_sculpt_mode_only(self):
        self.assertEqual(self.scene.panel_state()["multires"]["total"], 0)
        self.scene.multires_subdivide("subdivide")
        self.assertEqual(self.scene.panel_state()["multires"]["total"], 1)
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertNotIn("multires", self.scene.panel_state())

    def test_a_level_change_leaves_a_blender_undo_step_and_counts_it_only_if_it_was_pushed(self):
        self.scene.multires_subdivide("subdivide")
        self.scene.multires_subdivide("subdivide")
        with mock.patch("vrmodeler.blender.scene_multires.steps.push", return_value=True) as push:
            self.assertEqual(self.scene.multires_step("sculpt", -1), (True, "Sculpt level 1/2", 1))
        push.assert_called_once_with("Multires level")
        with mock.patch("vrmodeler.blender.scene_multires.steps.push", return_value=False):
            self.assertEqual(self.scene.multires_step("sculpt", 1), (True, "Sculpt level 2/2", 0))
        with mock.patch("vrmodeler.blender.scene_multires.steps.push") as push:
            self.assertEqual(self.scene.multires_step("sculpt", 1)[0], False)
        push.assert_not_called()


if __name__ == "__main__":
    unittest.main()
