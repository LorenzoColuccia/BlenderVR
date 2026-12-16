import os
import tempfile
import time
import unittest

import bl
from bl import bpy
from mathutils import Vector
from vrmodeler.blender import images, thumbs
from vrmodeler.core import files
from vrmodeler.blender.scene import BlenderScene

FACING_Y = (0.7071067811865476, 0.7071067811865476, 0.0, 0.0)


def write_png(path, width, height):
    image = bpy.data.images.new("probe", width, height, alpha=True)
    image.pixels = [0.2, 0.4, 0.6, 1.0] * (width * height)
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


class ImageObjectTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "front.png")
        write_png(self.path, 40, 20)
        self.scene = BlenderScene()

    def tearDown(self):
        self.temp.cleanup()

    def test_add_image_facing_the_user_and_pick_it(self):
        name = self.scene.add_image(self.path, (0.0, 1.0, 1.5), FACING_Y, 0.4)
        obj = bpy.data.objects[name]
        self.assertEqual(name, "front")
        self.assertTrue(images.is_image(obj))
        extent = tuple(round(v, 6) for v in images.extent(obj))
        self.assertEqual(extent, (-0.2, -0.1, 0.2, 0.1))
        normal = obj.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))
        self.assertAlmostEqual(normal.y, -1.0, places=5)
        self.assertEqual(self.scene.pick((0.1, 0.0, 1.55), (0.0, 1.0, 0.0)), "front")
        self.assertIsNone(self.scene.pick((0.3, 0.0, 1.5), (0.0, 1.0, 0.0)))
        self.assertEqual(self.scene.nearest((0.0, 0.95, 1.5), 0.1), "front")
        self.assertEqual(self.scene.nearest_image((0.25, 1.0, 1.5), 0.1), "front")
        self.assertAlmostEqual(self.scene.gap("front", (0.0, 0.9, 1.5)), 0.099, places=3)
        self.assertEqual(len(self.scene.box("front")), 8)
        self.assertEqual(self.scene.image_folder(), self.temp.name)
        self.assertIsNone(self.scene.add_image(os.path.join(self.temp.name, "no.png"),
                                               (0, 0, 0), FACING_Y, 0.4))

    def test_thumbnail_is_made_once_and_then_read_from_the_cache(self):
        thumbs.CACHE["folder"] = self.temp.name
        thumbs.CACHE["last"] = 0.0
        thumbs.request(self.path)
        deadline = time.time() + 5.0
        while not thumbs.CACHE["decode"] and time.time() < deadline:
            time.sleep(0.01)
        thumbs.pump()
        pixels = thumbs.CACHE["ready"].pop(self.path)
        self.assertEqual(pixels.shape, (thumbs.SIZE, thumbs.SIZE, 4))
        self.assertEqual(tuple(pixels[64, 64]), (51, 102, 153, 255))
        self.assertEqual(tuple(pixels[5, 64]), (0, 0, 0, 0))
        self.assertTrue(any(f.endswith(".npy") for f in os.listdir(self.temp.name)))
        self.assertFalse(any(i.name.startswith("front") for i in bpy.data.images))
        thumbs.request(self.path)
        while self.path not in thumbs.CACHE["ready"] and time.time() < deadline:
            time.sleep(0.01)
        self.assertEqual(thumbs.CACHE["ready"][self.path].shape, (128, 128, 4))
        thumbs.CACHE["ready"].clear()
        thumbs.CACHE["pending"].clear()
        thumbs.CACHE["folder"] = None

    def test_online_only_and_huge_files_get_a_placeholder_and_are_not_decoded(self):
        thumbs.CACHE["folder"] = self.temp.name
        thumbs.CACHE["decode"].clear()
        thumbs.CACHE["failed"].discard(self.path)
        allowed = files.thumbnail_allowed
        files.thumbnail_allowed = lambda info: False
        try:
            thumbs.request(self.path)
            deadline = time.time() + 5.0
            while self.path not in thumbs.CACHE["failed"] and time.time() < deadline:
                time.sleep(0.01)
        finally:
            files.thumbnail_allowed = allowed
        self.assertIn(self.path, thumbs.CACHE["failed"])
        self.assertEqual(thumbs.CACHE["decode"], [])
        self.assertIsNone(thumbs.texture(self.path))
        thumbs.CACHE["failed"].discard(self.path)
        thumbs.CACHE["pending"].clear()
        thumbs.CACHE["folder"] = None


class ThumbWorkerTests(unittest.TestCase):
    def drain(self):
        while not thumbs.REQUESTS.empty():
            thumbs.REQUESTS.get_nowait()

    def test_stopping_with_no_worker_leaves_no_stale_stop_message_for_the_next_one(self):
        thumbs.stop()
        self.drain()
        thumbs.stop()
        self.assertTrue(thumbs.REQUESTS.empty())
        self.assertIsNone(thumbs.CACHE["thread"])

    def test_stopping_a_running_worker_ends_it(self):
        self.drain()
        missing = os.path.join(tempfile.gettempdir(), "vrm-no-such-thumb.png")
        thumbs.request(missing)
        thread = thumbs.CACHE["thread"]
        thumbs.stop()
        thread.join(5.0)
        self.assertFalse(thread.is_alive())
        self.assertIsNone(thumbs.CACHE["thread"])
        thumbs.CACHE["pending"].discard(missing)
        thumbs.CACHE["failed"].discard(missing)
        self.drain()


class PreferencesAndDeleteTests(unittest.TestCase):
    def test_preferences_round_trip_and_delete(self):
        from vrmodeler.blender import paths
        cube = bl.reset_scene()
        scene = BlenderScene()
        with tempfile.TemporaryDirectory() as folder:
            saved = paths.user_file
            paths.user_file = lambda name: os.path.join(folder, name)
            try:
                self.assertEqual(scene.load_preferences(), {})
                scene.save_preferences({"outline": "box", "shortcuts": {"right:a": "delete"}})
                self.assertEqual(scene.load_preferences()["outline"], "box")
            finally:
                paths.user_file = saved
        bpy.ops.object.select_all(action="DESELECT")
        cube.select_set(True)
        bpy.context.view_layer.objects.active = cube
        name = cube.name
        self.assertTrue(scene.object_op("delete"))
        self.assertNotIn(name, bpy.data.objects)


class MaskOpsTests(unittest.TestCase):
    def test_operators_exist_and_voxel_estimate(self):
        from vrmodeler.blender import mask_ops
        for group, name, _ in mask_ops.OPS.values():
            self.assertIsNotNone(mask_ops.operator(group, name), name)
        cube = bl.reset_scene()
        cube.scale = (2.0, 2.0, 2.0)
        bpy.context.view_layer.update()
        self.assertAlmostEqual(mask_ops.estimate(cube, 0.1), 6.0 * 4.0 / 0.01, places=0)
        self.assertIsNone(mask_ops.sculpt_object())
        self.assertEqual(mask_ops.voxel_remesh(), (False, None))
        self.assertFalse(mask_ops.mask_op("clear"))
