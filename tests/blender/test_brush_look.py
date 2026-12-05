import unittest

import bl
from bl import bpy

from vrmodeler.blender import brush_look
from vrmodeler.blender.scene import BlenderScene


class BrushLookTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def tearDown(self):
        if self.cube.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    def sculpt(self, name):
        self.scene.set_mode("SCULPT")
        self.assertTrue(self.scene.set_brush(name))
        return bpy.context.scene.tool_settings.sculpt.brush

    def test_without_a_brush_there_is_nothing_to_show(self):
        self.assertEqual(self.scene.brush_look(), {"sign": None, "strength": None})

    def test_a_drawing_brush_adds_and_flipping_makes_it_subtract(self):
        brush = self.sculpt("Draw")
        self.assertEqual(brush.sculpt_brush_type, "DRAW")
        self.assertEqual(self.scene.brush_look()["sign"], "add")
        self.assertTrue(self.scene.flip_direction())
        self.assertEqual(self.scene.brush_look()["sign"], "subtract")
        self.assertTrue(self.scene.flip_direction())
        self.assertEqual(self.scene.brush_look()["sign"], "add")

    def test_inflate_adds_and_deflate_subtracts(self):
        brush = self.sculpt("Inflate/Deflate")
        self.assertEqual(brush.direction, "INFLATE")
        self.assertEqual(self.scene.brush_look()["sign"], "add")
        brush.direction = "DEFLATE"
        self.assertEqual(self.scene.brush_look()["sign"], "subtract")

    def test_brushes_that_move_or_smooth_the_surface_stay_neutral(self):
        for name in ("Smooth", "Grab", "Pinch/Magnify"):
            self.sculpt(name)
            self.assertIsNone(self.scene.brush_look()["sign"], name)

    def test_a_crease_starts_as_a_cut_and_a_stroke_of_clay_as_material(self):
        self.sculpt("Crease Sharp")
        self.assertEqual(self.scene.brush_look()["sign"], "subtract")
        self.sculpt("Clay Strips")
        self.assertEqual(self.scene.brush_look()["sign"], "add")

    def test_the_strength_follows_the_brush_setting(self):
        self.sculpt("Draw")
        self.scene.set_strength(0.35)
        self.assertAlmostEqual(self.scene.brush_look()["strength"], 0.35, places=5)
        self.scene.set_strength(0.9)
        self.assertAlmostEqual(self.scene.brush_look()["strength"], 0.9, places=5)

    def test_every_catalog_brush_with_a_sign_is_a_known_type(self):
        for name in brush_look.SIGNED:
            self.assertEqual(name, name.upper())
        self.assertFalse(brush_look.ADDS & brush_look.SUBTRACTS)


if __name__ == "__main__":
    unittest.main()
