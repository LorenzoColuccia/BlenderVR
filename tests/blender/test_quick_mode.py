import unittest
from unittest import mock

import bl
from bl import bpy

from vrmodeler.blender.scene import BlenderScene
from vrmodeler.blender.sculpt_bridge import SculptBridge


class QuickModeBlenderTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        bpy.context.view_layer.objects.active = bpy.data.objects["Box"]
        bpy.ops.object.mode_set(mode="SCULPT")
        self.scene = BlenderScene()

    def tearDown(self):
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_blender_accepts_the_two_stroke_modes_the_dab_can_send(self):
        items = bpy.ops.sculpt.brush_stroke.get_rna_type().properties["mode"].enum_items
        self.assertEqual({item.identifier for item in items}, {"NORMAL", "INVERT"})

    def test_the_mode_reaches_the_bridge_and_defaults_to_normal(self):
        with mock.patch.object(SculptBridge, "dab", return_value=True) as dab:
            self.scene.sculpt_dab([(0.0, 3.0, 0.5)], 1.0, 0.05, (0.0, 0.0, 0.0))
            self.scene.sculpt_dab([(0.0, 3.0, 0.5)], 1.0, 0.05, (0.0, 0.0, 0.0), "INVERT")
        self.assertEqual([call.args[-1] for call in dab.call_args_list], ["NORMAL", "INVERT"])

    def test_smooth_is_a_brush_that_can_be_switched_to_and_from(self):
        self.assertTrue(self.scene.set_brush("Draw"))
        self.assertTrue(self.scene.set_brush("Smooth"))
        self.assertEqual(self.scene.panel_state()["brush"], "Smooth")
        self.assertEqual(self.scene.sculpt_brush(), "SMOOTH")
        self.assertTrue(self.scene.set_brush("Draw"))
        self.assertEqual(self.scene.panel_state()["brush"], "Draw")


if __name__ == "__main__":
    unittest.main()
