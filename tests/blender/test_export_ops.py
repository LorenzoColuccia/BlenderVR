import os
import unittest

import numpy as np
from bl import bpy
from filekit import FileCase, add_sphere, obj_points, stl_points

from vrmodeler.blender import file_ops


class ExportOpsTests(FileCase):
    def test_the_stl_is_in_millimetres_and_sits_next_to_the_blend_file(self):
        self.saved()
        done, text = file_ops.export("stl")
        self.assertTrue(done, text)
        path = os.path.join(self.home, "model_Ball.stl")
        self.assertTrue(os.path.isfile(path))
        self.assertTrue(text.startswith("Exported model_Ball.stl in "))
        extent = np.abs(stl_points(path)).max()
        self.assertAlmostEqual(float(extent), 100.0, delta=0.5)

    def test_the_obj_keeps_the_scene_units(self):
        self.saved()
        done, _ = file_ops.export("obj")
        self.assertTrue(done)
        extent = np.abs(obj_points(os.path.join(self.home, "model_Ball.obj"))).max()
        self.assertAlmostEqual(float(extent), 0.1, delta=0.002)

    def test_the_glb_is_a_binary_gltf(self):
        self.saved()
        done, text = file_ops.export("glb")
        self.assertTrue(done, text)
        with open(os.path.join(self.home, "model_Ball.glb"), "rb") as handle:
            self.assertEqual(handle.read(4), b"glTF")

    def test_an_export_never_overwrites_the_one_before(self):
        self.saved()
        file_ops.export("stl")
        done, text = file_ops.export("stl")
        self.assertTrue(done)
        self.assertTrue(text.startswith("Exported model_Ball_001.stl"))
        self.assertTrue(os.path.isfile(os.path.join(self.home, "model_Ball.stl")))

    def test_an_unsaved_file_exports_to_the_default_folder(self):
        done, _ = file_ops.export("stl")
        self.assertTrue(done)
        self.assertTrue(os.path.isfile(os.path.join(self.home, "model_Ball.stl")))

    def test_only_the_selected_objects_are_exported_and_the_selection_comes_back(self):
        other = add_sphere("Far", (5.0, 0.0, 0.0))
        bpy.ops.object.select_all(action="DESELECT")
        self.ball.select_set(True)
        bpy.context.view_layer.objects.active = self.ball
        self.saved()
        done, _ = file_ops.export("stl")
        self.assertTrue(done)
        self.assertLess(np.abs(stl_points(os.path.join(self.home, "model_Ball.stl"))).max(), 101.0)
        self.assertTrue(self.ball.select_get())
        self.assertFalse(other.select_get())

    def test_several_selected_objects_share_one_file_named_after_the_blend(self):
        add_sphere("Far", (5.0, 0.0, 0.0))
        for obj in bpy.context.view_layer.objects:
            obj.select_set(True)
        self.saved()
        done, text = file_ops.export("stl")
        self.assertTrue(done, text)
        path = os.path.join(self.home, "model.stl")
        self.assertGreater(np.abs(stl_points(path)).max(), 4000.0)

    def test_the_active_object_is_exported_when_nothing_is_selected(self):
        self.saved()
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = self.ball
        done, _ = file_ops.export("obj")
        self.assertTrue(done)
        self.assertFalse(self.ball.select_get())

    def test_nothing_to_export_says_so_and_writes_nothing(self):
        self.saved()
        bpy.ops.object.delete()
        self.assertEqual(file_ops.export("stl"), (False, file_ops.NOTHING))
        self.assertEqual(os.listdir(self.home), ["model.blend"])

    def test_an_unknown_kind_is_refused(self):
        self.assertEqual(file_ops.export("fbx"), (False, "Unknown export"))
        self.assertEqual(file_ops.run("fbx"), (False, "Unknown export"))

    def test_the_edits_of_an_object_in_edit_mode_are_exported(self):
        self.saved()
        import bmesh

        bpy.ops.object.mode_set(mode="EDIT")
        mesh = bmesh.from_edit_mesh(self.ball.data)
        for vertex in mesh.verts:
            vertex.co.x += 5.0
        bmesh.update_edit_mesh(self.ball.data)
        done, _ = file_ops.export("obj")
        self.assertTrue(done)
        xs = obj_points(os.path.join(self.home, "model_Ball.obj"))[:, 0]
        self.assertGreater(float(xs.min()), 4.8)
        self.assertEqual(self.ball.mode, "EDIT")

    def test_the_mode_the_exporter_leaves_is_given_back(self):
        self.saved()
        bpy.ops.object.mode_set(mode="SCULPT")
        for kind in ("obj", "stl", "glb"):
            done, text = file_ops.export(kind)
            self.assertTrue(done, text)
            self.assertEqual(self.ball.mode, "SCULPT", kind)

    def test_an_object_name_with_odd_characters_makes_a_safe_file_name(self):
        self.ball.name = "Testa: v2/finale"
        self.saved()
        done, text = file_ops.export("stl")
        self.assertTrue(done, text)
        self.assertTrue(os.path.isfile(os.path.join(self.home, "model_Testa_ v2_finale.stl")))


if __name__ == "__main__":
    unittest.main()
