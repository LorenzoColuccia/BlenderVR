import random
import time
import unittest

import bl
from bl import bpy
from mathutils import Vector
from scenes import (build_scene, reference_image_hit, reference_nearest,
                    reference_nearest_image)
from vrmodeler.blender import images, index
from vrmodeler.blender.scene import BlenderScene


class IndexTests(unittest.TestCase):
    def setUp(self):
        index.INDEX.clock = time.monotonic
        index.INDEX.invalidate()
        build_scene(60, 11)
        self.scene = BlenderScene()
        self.rng = random.Random(5)

    def tearDown(self):
        index.INDEX.clock = time.monotonic
        index.INDEX.invalidate()

    def random_point(self):
        return (self.rng.uniform(-11, 11), self.rng.uniform(-11, 11), self.rng.uniform(-4, 4))

    def test_nearest_matches_the_exact_search(self):
        found = 0
        for _ in range(300):
            point = self.random_point()
            radius = self.rng.choice((0.0, 0.05, 0.12, 0.5, 2.0))
            expected = reference_nearest(point, radius)
            found += expected is not None
            self.assertEqual(self.scene.nearest(point, radius), expected, (point, radius))
        self.assertGreater(found, 20)

    def test_points_on_the_objects_are_found(self):
        for name in ("Rand0", "Rand7", "Pic1", "Axes", "Lamp", "Flat"):
            point = tuple(bpy.data.objects[name].matrix_world.translation)
            self.assertEqual(self.scene.nearest(point, 0.001), reference_nearest(point, 0.001))
            self.assertIsNotNone(self.scene.nearest(point, 0.001), name)

    def test_nearest_image_matches_the_exact_search(self):
        for _ in range(200):
            point = self.random_point()
            radius = self.rng.choice((0.05, 0.3, 1.5, 4.0))
            self.assertEqual(self.scene.nearest_image(point, radius),
                             reference_nearest_image(point, radius), (point, radius))

    def aimed_ray(self):
        obj = bpy.data.objects[f"Pic{self.rng.randrange(3)}"]
        x0, y0, x1, y1 = images.extent(obj)
        target = obj.matrix_world @ Vector((self.rng.uniform(x0, x1), self.rng.uniform(y0, y1), 0.0))
        origin = Vector(self.random_point())
        return tuple(origin), tuple((target - origin).normalized())

    def test_image_hit_matches_the_exact_search(self):
        hits = 0
        for turn in range(200):
            origin, direction = self.aimed_ray()
            if turn % 4 == 0:
                direction = tuple(-v for v in direction)
            expected = reference_image_hit(origin, direction, 30.0)
            hits += expected is not None
            self.assertEqual(self.scene.image_hit(origin, direction, 30.0), expected)
        self.assertGreater(hits, 60)

    def test_pictures_lists_the_visible_images_only(self):
        names = sorted(o.name for o in index.INDEX.pictures())
        self.assertEqual(names, ["Pic0", "Pic1", "Pic2"])
        bpy.data.objects["Pic1"].hide_viewport = True
        self.assertEqual(sorted(o.name for o in index.INDEX.pictures()), ["Pic0", "Pic2"])

    def test_shortlist_stays_small_in_a_big_scene(self):
        build_scene(500, 3, 20.0)
        sizes = []
        for _ in range(40):
            sizes.append(len(index.INDEX.shortlist(self.random_point(), 0.12)))
        self.assertLess(max(sizes), 12)
        self.assertLess(sum(sizes) / len(sizes), 3.0)

    def test_selected_matches_select_get(self):
        layer = bpy.context.view_layer
        self.scene.deselect_all()
        self.assertEqual(self.scene.selected(), [])
        for name in ("Rand1", "Rand4", "Pic2", "Ball"):
            bpy.data.objects[name].select_set(True)
        expected = sorted(o.name for o in layer.objects if o.select_get())
        self.assertEqual(sorted(self.scene.selected()), expected)
        self.assertEqual(len(expected), 4)
        self.scene.select_only("Rand4")
        self.assertEqual(self.scene.selected(), ["Rand4"])
        self.scene.deselect_all()
        self.assertEqual(self.scene.selected(), [])


if __name__ == "__main__":
    unittest.main()
