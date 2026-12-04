import unittest
from unittest import mock

import numpy as np
from bl import bpy
from colorkit import RED, paint_attribute, sphere

from vrmodeler.blender import color_ops, theme, widgets
from vrmodeler.blender.brush_settings import BrushSettings
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core.panel import Item


class PickTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere(32, 16)
        BrushSettings().set_brush("Paint Soft")

    def colour_by_side(self, domain):
        layer = paint_attribute(self.obj, domain)
        mesh = self.obj.data
        if domain == "POINT":
            owner = np.arange(len(mesh.vertices))
        else:
            owner = np.empty(len(mesh.loops), dtype=np.int32)
            mesh.loops.foreach_get("vertex_index", owner)
        x = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.attributes["position"].data.foreach_get("vector", x)
        side = x.reshape(-1, 3)[owner][:, 0]
        values = np.where(side[:, None] > 0.0, [0.8, 0.2, 0.2, 1.0], [0.2, 0.2, 0.8, 1.0])
        layer.data.foreach_set("color_srgb", values.astype(np.float32).ravel())
        return layer

    def test_the_colour_under_the_ray_becomes_the_brush_colour(self):
        for domain in ("POINT", "CORNER"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            self.obj = sphere(32, 16)
            BrushSettings().set_brush("Paint Soft")
            self.colour_by_side(domain)
            rgb, text = color_ops.pick((2.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
            np.testing.assert_allclose(rgb, [0.8, 0.2, 0.2], atol=0.01, err_msg=domain)
            self.assertEqual(text, "Picked #CC3333")
            np.testing.assert_allclose(color_ops.current(), rgb, atol=1e-6)
            rgb, _ = color_ops.pick((-2.0, 0.0, 0.0), (1.0, 0.0, 0.0))
            np.testing.assert_allclose(rgb, [0.2, 0.2, 0.8], atol=0.01, err_msg=domain)

    def test_a_ray_beside_the_object_picks_nothing_and_keeps_the_colour(self):
        self.colour_by_side("POINT")
        color_ops.set_color(RED)
        self.assertEqual(color_ops.pick((2.0, 3.0, 0.0), (-1.0, 0.0, 0.0)), (None, color_ops.MISS))
        np.testing.assert_allclose(color_ops.current(), RED, atol=1e-6)

    def test_an_object_without_colours_says_so(self):
        self.assertEqual(color_ops.pick((2.0, 0.0, 0.0), (-1.0, 0.0, 0.0)), (None, color_ops.NO_COLOR))

    def test_the_pick_works_through_a_turned_and_scaled_object(self):
        self.colour_by_side("POINT")
        self.obj.rotation_euler = (0.0, 0.0, np.pi)
        self.obj.scale = (2.0, 2.0, 2.0)
        bpy.context.view_layer.update()
        rgb, _ = color_ops.pick((4.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
        np.testing.assert_allclose(rgb, [0.2, 0.2, 0.8], atol=0.01)


class SceneAndWidgetTests(unittest.TestCase):
    def test_the_scene_hands_the_calls_to_the_module(self):
        scene = BlenderScene.__new__(BlenderScene)
        for method, args, name, result in (("set_paint_color", (RED,), "set_color", True),
                                           ("paint_fill", (), "fill", (True, "x", 1)),
                                           ("paint_pick", ((0, 0, 1), (0, 0, -1)), "pick", (RED, "x"))):
            with mock.patch.object(color_ops, name, return_value=result) as inner:
                self.assertEqual(getattr(scene, method)(*args), result)
            inner.assert_called_once_with(*args)

    def test_the_panel_state_has_the_paint_colour_only_with_a_paint_brush(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sphere()
        scene = BlenderScene()
        scene.set_brush("Draw")
        self.assertNotIn("paint", scene.panel_state())
        scene.set_brush("Paint Soft")
        self.assertIn("paint", scene.panel_state())
        self.assertEqual(scene.panel_state()["paint"]["show"], False)

    def test_a_swatch_is_filled_with_its_colour_ringed_when_chosen_and_has_no_text(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        theme.reset()
        palette = theme.colors()
        item = Item("color:3", "#D93636", (0.0, 0.0, 0.03, 0.02), "swatch")
        shapes, text = widgets.widget(item, None, palette, "SCULPT")
        self.assertIsNone(text)
        fill = shapes[-1][1]
        self.assertEqual(fill[:3], (0xD9 / 255.0, 0x36 / 255.0, 0x36 / 255.0))
        chosen, _ = widgets.widget(Item("color:3", "#D93636", item.rect, "swatch", on=True), None,
                                   palette, "SCULPT")
        self.assertEqual(chosen[0][1], widgets.WHITE_TEXT)
        broken, _ = widgets.widget(Item("color:3", "nonsense", item.rect, "swatch"), None, palette, "SCULPT")
        self.assertEqual(broken[-1][1], widgets.DIM)
        lit, _ = widgets.widget(item, "color:3", palette, "SCULPT")
        self.assertGreater(lit[-1][1][0], fill[0])


if __name__ == "__main__":
    unittest.main()
