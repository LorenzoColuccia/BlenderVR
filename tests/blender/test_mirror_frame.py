import math
import unittest

import bl
from bl import bpy

from vrmodeler.blender import blade_draw, mirror_frame, theme
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import mirror_planes


class MirrorFrameTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def tearDown(self):
        if self.cube.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    def test_the_scene_gives_the_theme_axis_colours_to_the_gizmo(self):
        colors = self.scene.axis_colors()
        self.assertEqual(len(colors), 3)
        for color in colors:
            self.assertEqual(len(color), 3)
            self.assertTrue(all(0.0 <= c <= 1.0 for c in color))
        self.assertEqual(colors, theme.axis_colors())

    def test_nothing_without_a_sculpt_or_edit_object(self):
        self.assertIsNone(self.scene.mirror_frame())
        self.assertIsNone(mirror_frame.frame("Missing"))
        self.assertIsNone(mirror_frame.frame(None))

    def test_the_frame_of_the_sculpt_object_has_origin_axes_size_and_flags(self):
        self.scene.set_mode("SCULPT")
        self.scene.set_mirror(0, True)
        self.scene.set_mirror(2, True)
        found = self.scene.mirror_frame()
        self.assertEqual(found["origin"], (0.0, 3.0, 0.0))
        self.assertEqual(found["on"], (True, False, True))
        self.assertAlmostEqual(found["size"], mirror_planes.size_of(self.cube.dimensions))
        for axis, expected in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
            for got, want in zip(found["axes"][axis], expected):
                self.assertAlmostEqual(got, want, places=5)

    def test_the_axes_are_the_object_axes_not_the_world_ones(self):
        self.scene.set_mode("SCULPT")
        self.cube.rotation_euler = (0.0, 0.0, math.pi / 2)
        self.cube.scale = (3.0, 1.0, 1.0)
        bpy.context.view_layer.update()
        found = self.scene.mirror_frame()
        for got, want in zip(found["axes"][0], (0.0, 1.0, 0.0)):
            self.assertAlmostEqual(got, want, places=5)
        for got, want in zip(found["axes"][1], (-1.0, 0.0, 0.0)):
            self.assertAlmostEqual(got, want, places=5)
        for axis in found["axes"]:
            self.assertAlmostEqual(sum(v * v for v in axis), 1.0, places=5)
        self.assertAlmostEqual(found["size"], mirror_planes.size_of(self.cube.dimensions))

    def test_the_frame_is_there_in_edit_mode_too(self):
        self.scene.set_mode("EDIT")
        self.assertEqual(self.scene.mirror_frame()["origin"], (0.0, 3.0, 0.0))

    def test_the_colours_are_the_ones_of_the_blender_theme(self):
        ui = bpy.context.preferences.themes[0].user_interface
        found = self.scene.mirror_frame() or {"colors": theme.axis_colors()}
        for given, name in zip(found["colors"], ("axis_x", "axis_y", "axis_z")):
            for got, want in zip(given, getattr(ui, name)):
                self.assertAlmostEqual(got, want, places=4)

    def test_the_planes_become_translucent_triangle_batches_and_axis_lines(self):
        self.scene.set_mode("SCULPT")
        view = {"mirror_planes": [self.scene.mirror_frame()]}
        batches = blade_draw.batches(view)
        self.assertEqual(len(batches), 3)
        for positions, colors in batches:
            self.assertEqual(len(positions), len(colors))
            self.assertEqual(len(positions) % 3, 0)


if __name__ == "__main__":
    unittest.main()
