import unittest

import numpy as np
from bl import bpy
from colorkit import RED, colours, paint_attribute, sphere

from vrmodeler.blender import color_ops
from vrmodeler.blender.brush_settings import BrushSettings
from vrmodeler.blender.scene import BlenderScene


class ColorOpsTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.settings = BrushSettings()

    def paint_brush(self):
        self.assertTrue(self.settings.set_brush("Paint Soft"))

    def test_only_a_paint_brush_has_a_colour_state(self):
        self.assertTrue(self.settings.set_brush("Draw"))
        self.assertIsNone(color_ops.state())
        self.paint_brush()
        state = color_ops.state()
        self.assertEqual(len(state["color"]), 3)
        self.assertFalse(state["show"])

    def test_the_colour_goes_to_the_unified_settings_or_to_the_brush(self):
        self.paint_brush()
        paint = color_ops.paint_settings()
        paint.unified_paint_settings.use_unified_color = True
        self.assertTrue(color_ops.set_color(RED))
        np.testing.assert_allclose(tuple(paint.unified_paint_settings.color), RED, atol=1e-6)
        np.testing.assert_allclose(color_ops.current(), RED, atol=1e-6)
        paint.unified_paint_settings.use_unified_color = False
        self.assertTrue(color_ops.set_color((0.1, 0.2, 0.3)))
        np.testing.assert_allclose(tuple(paint.brush.color), (0.1, 0.2, 0.3), atol=1e-6)
        np.testing.assert_allclose(color_ops.current(), (0.1, 0.2, 0.3), atol=1e-6)

    def test_viewing_the_colours_follows_the_look_setting(self):
        scene = BlenderScene()
        self.assertFalse(color_ops.shown())
        scene.look_set("color", "VERTEX")
        self.assertTrue(color_ops.shown())
        scene.look_set("color", "MATERIAL")
        self.assertFalse(color_ops.shown())

    def test_a_fill_makes_a_white_based_colour_layer_when_there_is_none_and_paints_it(self):
        self.paint_brush()
        color_ops.set_color(RED)
        done, text, steps = color_ops.fill()
        self.assertTrue(done)
        self.assertEqual(steps, 0)
        layer = self.obj.data.color_attributes.active_color
        self.assertEqual((layer.name, layer.domain, layer.data_type), ("Color", "POINT", "FLOAT_COLOR"))
        np.testing.assert_allclose(colours(layer)[:, :3], np.tile(RED, (len(layer.data), 1)), atol=1e-4)
        np.testing.assert_allclose(colours(layer)[:, 3], 1.0)
        self.assertEqual(text, f"Filled {len(self.obj.data.vertices)} vertices with #D93636")
        self.assertEqual(self.obj.data.color_attributes.render_color_index, 0)

    def test_a_fill_uses_the_layer_that_is_already_active_and_does_not_add_another(self):
        layer = paint_attribute(self.obj)
        self.paint_brush()
        color_ops.set_color(RED)
        self.assertTrue(color_ops.fill()[0])
        self.assertEqual([a.name for a in self.obj.data.color_attributes], ["Paint"])
        np.testing.assert_allclose(colours(layer)[0, :3], RED, atol=1e-4)

    def test_the_mask_protects_and_the_hidden_vertices_stay(self):
        layer = paint_attribute(self.obj)
        count = len(self.obj.data.vertices)
        mask = self.obj.data.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        values = np.zeros(count, dtype=np.float32)
        values[: count // 2] = 1.0
        mask.data.foreach_set("value", values)
        self.paint_brush()
        color_ops.set_color(RED)
        done, text, _ = color_ops.fill()
        self.assertTrue(done)
        found = colours(layer)
        half = count // 2
        np.testing.assert_allclose(found[:half, :3], np.tile([0.2, 0.4, 0.6], (half, 1)), atol=1e-4)
        np.testing.assert_allclose(found[half:, :3], np.tile(RED, (count - half, 1)), atol=1e-4)
        self.assertEqual(text, f"Filled {count - count // 2} vertices with #D93636")

    def test_a_half_mask_mixes_the_old_and_the_new_colour(self):
        layer = paint_attribute(self.obj, value=(0.0, 0.0, 0.0, 1.0))
        mask = self.obj.data.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        mask.data.foreach_set("value", np.full(len(self.obj.data.vertices), 0.5, dtype=np.float32))
        self.paint_brush()
        color_ops.set_color((1.0, 1.0, 1.0))
        color_ops.fill()
        np.testing.assert_allclose(colours(layer)[:, :3], 0.5, atol=1e-3)

    def test_everything_masked_is_refused_and_changes_nothing(self):
        layer = paint_attribute(self.obj)
        mask = self.obj.data.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        mask.data.foreach_set("value", np.ones(len(self.obj.data.vertices), dtype=np.float32))
        self.paint_brush()
        self.assertEqual(color_ops.fill(), (False, color_ops.ALL_MASKED, 0))
        np.testing.assert_allclose(colours(layer)[0, :3], [0.2, 0.4, 0.6], atol=1e-4)

    def test_a_fill_works_on_a_corner_layer_and_a_byte_layer(self):
        for domain, kind in (("CORNER", "FLOAT_COLOR"), ("POINT", "BYTE_COLOR"), ("CORNER", "BYTE_COLOR")):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            self.obj = sphere()
            layer = paint_attribute(self.obj, domain, kind)
            BrushSettings().set_brush("Paint Soft")
            color_ops.set_color(RED)
            self.assertTrue(color_ops.fill()[0], (domain, kind))
            np.testing.assert_allclose(colours(layer)[:, :3], np.tile(RED, (len(layer.data), 1)),
                                       atol=0.01, err_msg=f"{domain} {kind}")

    def test_without_an_object_in_sculpt_mode_a_fill_says_so(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertEqual(color_ops.fill(), (False, color_ops.NO_OBJECT, 0))
        self.assertEqual(color_ops.pick((0, 0, 2), (0, 0, -1)), (None, color_ops.NO_OBJECT))


if __name__ == "__main__":
    unittest.main()
