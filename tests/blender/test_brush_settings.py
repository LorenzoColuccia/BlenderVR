import unittest

import bl
from bl import bpy
from vrmodeler.blender.brush_settings import opposite
from vrmodeler.blender.scene import BlenderScene


class BrushSettingsTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def tearDown(self):
        if self.cube.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    def test_object_mode_state(self):
        self.assertEqual(self.scene.panel_state(), {"mode": "OBJECT", "can_sculpt": True})
        self.assertFalse(self.scene.set_mode("OBJECT"))

    def test_sculpt_settings_round_trip(self):
        self.assertTrue(self.scene.set_mode("SCULPT"))
        state = self.scene.panel_state()
        self.assertEqual(state["mode"], "SCULPT")
        self.assertEqual(state["mirror"], (False, False, False))
        self.assertEqual(state["direction"], "ADD")
        self.scene.set_mirror(0, True)
        self.assertTrue(self.cube.data.use_mirror_x)
        self.assertTrue(self.scene.flip_direction())
        self.scene.set_strength(1.5)
        state = self.scene.panel_state()
        self.assertEqual(state["direction"], "SUBTRACT")
        self.assertEqual(state["strength"], 1.0)
        self.assertTrue(self.scene.set_brush("Clay Strips"))
        self.assertEqual(self.scene.panel_state()["brush"], "Clay Strips")
        self.assertEqual(self.scene.sculpt_brush(), "CLAY_STRIPS")
        self.assertFalse(self.scene.set_brush("No Such Brush"))
        self.assertTrue(self.scene.set_mode("OBJECT"))
        self.assertEqual(self.cube.mode, "OBJECT")

    def test_opposite_directions(self):
        self.assertEqual(opposite("PINCH"), "MAGNIFY")
        self.assertEqual(opposite("INFLATE"), "DEFLATE")
        self.assertIsNone(opposite("DEFAULT"))


if __name__ == "__main__":
    unittest.main()
