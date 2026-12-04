import os
import unittest
from unittest import mock

from bl import bpy
from filekit import FileCase, add_sphere

from vrmodeler.blender import file_ops
from vrmodeler.blender.scene import BlenderScene


class FileOpsTests(FileCase):
    def test_an_unsaved_file_has_no_name(self):
        info = file_ops.state()
        self.assertEqual(info["name"], "")
        self.assertIsInstance(info["dirty"], bool)

    def test_the_first_save_goes_to_the_default_folder_and_names_the_file(self):
        done, text = file_ops.save()
        self.assertTrue(done)
        path = os.path.join(self.home, "model.blend")
        self.assertTrue(os.path.isfile(path))
        self.assertEqual(os.path.normcase(bpy.data.filepath), os.path.normcase(path))
        self.assertTrue(text.startswith("Saved model.blend in "))
        self.assertEqual(file_ops.state(), {"name": "model.blend", "dirty": False})

    def test_the_first_save_never_overwrites_a_file_already_there(self):
        os.makedirs(self.home)
        old = os.path.join(self.home, "model.blend")
        with open(old, "wb") as handle:
            handle.write(b"keep me")
        done, _ = file_ops.save()
        self.assertTrue(done)
        with open(old, "rb") as handle:
            self.assertEqual(handle.read(), b"keep me")
        self.assertEqual(file_ops.state()["name"], "model_001.blend")

    def test_a_later_save_writes_the_same_file(self):
        path = self.saved()
        add_sphere("Second", (1.0, 0.0, 0.0))
        done, text = file_ops.save()
        self.assertTrue(done)
        self.assertTrue(text.startswith("Saved model.blend in "))
        self.assertEqual(os.path.normcase(bpy.data.filepath), os.path.normcase(path))
        self.assertFalse(file_ops.state()["dirty"])
        self.assertEqual(sorted(n for n in os.listdir(self.home) if n.endswith(".blend")), ["model.blend"])

    def test_a_new_version_is_a_numbered_copy_that_becomes_the_current_file(self):
        self.saved()
        done, text = file_ops.save_version()
        self.assertTrue(done)
        self.assertTrue(text.startswith("Saved model_001.blend in "))
        self.assertEqual(file_ops.state()["name"], "model_001.blend")
        file_ops.save_version()
        self.assertEqual(file_ops.state()["name"], "model_002.blend")
        found = sorted(n for n in os.listdir(self.home) if n.endswith(".blend"))
        self.assertEqual(found, ["model.blend", "model_001.blend", "model_002.blend"])

    def test_a_new_version_of_an_unsaved_file_is_a_first_save(self):
        done, _ = file_ops.save_version()
        self.assertTrue(done)
        self.assertEqual(file_ops.state()["name"], "model.blend")

    def test_a_save_that_cannot_write_says_so(self):
        with mock.patch.object(file_ops, "ready", return_value=False):
            self.assertEqual(file_ops.save(), (False, file_ops.FAILED))
        self.assertEqual(file_ops.state()["name"], "")

    def test_the_scene_hands_the_calls_to_the_module(self):
        scene = BlenderScene.__new__(BlenderScene)
        with mock.patch.object(file_ops, "run", return_value=(True, "ok")) as inner:
            self.assertEqual(scene.file_op("stl"), (True, "ok"))
        inner.assert_called_once_with("stl")
        with mock.patch.object(file_ops, "state", return_value={"name": "a", "dirty": False}) as inner:
            self.assertEqual(scene.file_state(), {"name": "a", "dirty": False})
        inner.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()


if __name__ == "__main__":
    unittest.main()
