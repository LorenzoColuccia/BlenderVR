import random
import time
import unittest

import bl
from bl import bpy
from mathutils import Matrix
from scenes import build_scene, reference_nearest
from vrmodeler.blender import index
from vrmodeler.blender.scene import BlenderScene


class IndexChangeTests(unittest.TestCase):
    def setUp(self):
        index.INDEX.clock = time.monotonic
        index.INDEX.invalidate()
        build_scene(60, 11)
        self.scene = BlenderScene()
        self.rng = random.Random(5)

    def tearDown(self):
        index.INDEX.clock = time.monotonic
        index.INDEX.invalidate()

    def test_flags_are_seen_at_once(self):
        point = tuple(bpy.data.objects["Rand3"].matrix_world.translation)
        self.assertIsNotNone(self.scene.nearest(point, 0.001))
        for flag in ("hide_select", "hide_viewport"):
            for obj in bpy.data.objects:
                setattr(obj, flag, True)
            self.assertIsNone(self.scene.nearest(point, 0.5), flag)
            for obj in bpy.data.objects:
                setattr(obj, flag, False)
            self.assertIsNotNone(self.scene.nearest(point, 0.001), flag)

    def test_new_and_removed_objects_are_seen_at_once(self):
        self.assertIsNone(self.scene.nearest((50.0, 50.0, 50.0), 0.5))
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(50.0, 50.0, 50.0))
        added = bpy.context.active_object.name
        self.assertEqual(self.scene.nearest((50.0, 50.0, 50.0), 0.5), added)
        bpy.data.objects.remove(bpy.data.objects[added])
        self.assertIsNone(self.scene.nearest((50.0, 50.0, 50.0), 0.5))

    def test_replaced_object_with_the_same_count_is_seen(self):
        bl.reset_scene()
        self.assertEqual(self.scene.nearest((4.0, 0.0, 0.0), 0.1), "Ball")
        bpy.data.objects.remove(bpy.data.objects["Ball"])
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(4.0, 0.0, 0.0))
        added = bpy.context.active_object.name
        self.assertEqual(self.scene.nearest((4.0, 0.0, 0.0), 0.1), added)

    def test_moved_objects_are_seen_at_once(self):
        obj = bpy.data.objects["Rand5"]
        self.assertIsNone(self.scene.nearest((40.0, 0.0, 0.0), 0.2))
        obj.location = (40.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        self.assertEqual(self.scene.nearest((40.0, 0.0, 0.0), 0.2), "Rand5")
        self.scene.set_pose("Rand5", ((-40.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0)))
        self.assertEqual(self.scene.nearest((-40.0, 0.0, 0.0), 0.2), "Rand5")
        self.assertIsNone(self.scene.nearest((40.0, 0.0, 0.0), 0.2))

    def test_eye_toggle_is_seen_after_the_interval(self):
        now = [100.0]
        index.INDEX.clock = lambda: now[0]
        point = tuple(bpy.data.objects["Rand9"].matrix_world.translation)
        self.assertEqual(self.scene.nearest(point, 0.0), reference_nearest(point, 0.0))
        bpy.data.objects["Rand9"].hide_set(True)
        now[0] += index.TTL + 0.01
        self.assertNotEqual(self.scene.nearest(point, 0.0), "Rand9")
        self.assertEqual(self.scene.nearest(point, 0.0), reference_nearest(point, 0.0))
        bpy.data.objects["Rand9"].hide_set(False)
        now[0] += index.TTL + 0.01
        self.assertEqual(self.scene.nearest(point, 0.0), reference_nearest(point, 0.0))

    def test_grown_geometry_is_seen_after_the_interval(self):
        bl.reset_scene()
        now = [10.0]
        index.INDEX.clock = lambda: now[0]
        far = (0.0, 5.0, 0.0)
        self.assertIsNone(self.scene.nearest(far, 0.1))
        bpy.data.objects["Box"].data.transform(Matrix.Scale(6.0, 4))
        bpy.context.view_layer.update()
        now[0] += index.TTL + 0.01
        self.assertEqual(self.scene.nearest(far, 0.1), "Box")

    def test_resized_image_is_seen_after_the_interval(self):
        bl.reset_scene()
        picture = bpy.data.images.new("solo", 16, 12)
        obj = bpy.data.objects.new("Solo", None)
        obj.empty_display_type = "IMAGE"
        obj.data = picture
        obj.empty_display_size = 0.6
        obj.empty_image_offset = (-0.5, -0.5)
        obj.location = (10.0, 10.0, 10.0)
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        now = [10.0]
        index.INDEX.clock = lambda: now[0]
        probe = (11.5, 10.0, 10.0)
        self.assertIsNone(self.scene.nearest_image(probe, 0.01))
        obj.empty_display_size = 6.0
        now[0] += index.TTL + 0.01
        self.assertEqual(self.scene.nearest_image(probe, 0.01), "Solo")
        self.assertEqual(self.scene.nearest(probe, 0.01), "Solo")

    def test_removed_objects_do_not_crash_the_lookups(self):
        self.scene.select_only("Rand2")
        bpy.data.objects.new("Orphan", None)
        self.assertIsNotNone(self.scene.nearest(tuple(bpy.data.objects["Rand2"].matrix_world.translation), 0.01))
        for name in ("Rand2", "Rand3", "Pic0"):
            bpy.data.objects.remove(bpy.data.objects[name])
        self.assertIsNone(self.scene.nearest((200.0, 0.0, 0.0), 0.1))
        self.assertIsNone(self.scene.nearest_image((200.0, 0.0, 0.0), 0.1))
        self.assertEqual(sorted(o.name for o in index.INDEX.pictures()), ["Pic1", "Pic2"])
        self.assertNotIn("Rand2", self.scene.selected())
        self.scene.select_only("Rand4")
        self.assertEqual(self.scene.selected(), ["Rand4"])
        self.scene.deselect_all()
        self.assertEqual(self.scene.selected(), [])

    def test_empty_scene_and_no_candidates(self):
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj)
        self.assertIsNone(self.scene.nearest((0.0, 0.0, 0.0), 5.0))
        self.assertIsNone(self.scene.nearest_image((0.0, 0.0, 0.0), 5.0))
        self.assertIsNone(self.scene.image_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 10.0))
        self.assertEqual(index.INDEX.pictures(), [])
        self.assertEqual(self.scene.selected(), [])


if __name__ == "__main__":
    unittest.main()
