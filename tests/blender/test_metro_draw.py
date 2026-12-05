import unittest
from unittest import mock

from bl import bpy

from vrmodeler.blender import draw, icons

TAG = {"pose": ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 1.0), "text": "10.0 cm"}


class MetroDrawTests(unittest.TestCase):
    def test_the_metro_tile_has_an_icon_of_blenders_own_ruler(self):
        self.assertEqual(icons.TOOL_ICONS["metro"], "ops.view3d.ruler")
        points, colors = icons.tool_triangles("metro")
        self.assertGreater(len(points), 0)
        self.assertEqual(len(points), len(colors))
        self.assertEqual(len(points) % 3, 0)

    def test_the_transform_tiles_have_icons_of_blenders_own_gizmo_tools(self):
        names = {"move": "ops.transform.translate", "rotate": "ops.transform.rotate",
                 "scale": "ops.transform.resize"}
        for tool, name in names.items():
            self.assertEqual(icons.TOOL_ICONS[tool], name)
            points, colors = icons.tool_triangles(tool)
            self.assertGreater(len(points), 0)
            self.assertEqual(len(points), len(colors))
            self.assertEqual(len(points) % 3, 0)

    def test_the_icon_file_ships_with_this_blender(self):
        folder = bpy.utils.system_resource("DATAFILES", path="icons")
        self.assertTrue(folder)

    def test_every_label_is_drawn_as_a_badge_without_depth(self):
        with mock.patch.object(draw.panel_draw, "draw_badge") as badge, \
                mock.patch.object(draw.gpu.state, "depth_test_set") as depth:
            draw.draw_tags({"tags": [TAG, dict(TAG, text="5.0 cm")]})
        self.assertEqual([c.args[0]["text"] for c in badge.call_args_list], ["10.0 cm", "5.0 cm"])
        depth.assert_called_once_with("NONE")

    def test_without_labels_nothing_is_touched(self):
        with mock.patch.object(draw.panel_draw, "draw_badge") as badge, \
                mock.patch.object(draw.gpu.state, "depth_test_set") as depth:
            draw.draw_tags({})
            draw.draw_tags({"tags": []})
        badge.assert_not_called()
        depth.assert_not_called()

    def test_the_labels_are_part_of_the_scene_pass(self):
        view = {"tags": [TAG]}
        calls = []
        with mock.patch.object(draw, "current", return_value=view), \
                mock.patch.object(draw, "guarded", side_effect=lambda name, *a: calls.append(name)), \
                mock.patch.object(draw.gpu.state, "depth_test_get", return_value="NONE"), \
                mock.patch.object(draw.gpu.state, "depth_mask_get", return_value=False), \
                mock.patch.object(draw.gpu.state, "blend_set"), \
                mock.patch.object(draw.gpu.state, "depth_test_set"), \
                mock.patch.object(draw.gpu.state, "depth_mask_set"):
            draw.draw_scene(None)
        self.assertIn("tags", calls)
        self.assertLess(calls.index("lines"), calls.index("tags"))


if __name__ == "__main__":
    unittest.main()
