import unittest
from unittest import mock

import bl

from vrmodeler.blender import draw

ITEM = {"pose": ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0, 0.0), 1.0), "lines": [("Right A", "Undo")]}


class HintDrawTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()

    def test_every_legend_is_drawn_without_depth(self):
        with mock.patch.object(draw.panel_draw, "draw_hints") as hints, \
                mock.patch.object(draw.gpu.state, "depth_test_set") as depth:
            draw.draw_hints({"hints": [ITEM, dict(ITEM)]})
        self.assertEqual(hints.call_count, 2)
        hints.assert_called_with(ITEM)
        depth.assert_called_once_with("NONE")

    def test_without_a_legend_nothing_is_touched(self):
        with mock.patch.object(draw.panel_draw, "draw_hints") as hints, \
                mock.patch.object(draw.gpu.state, "depth_test_set") as depth:
            draw.draw_hints({})
            draw.draw_hints({"hints": []})
        hints.assert_not_called()
        depth.assert_not_called()

    def test_the_legend_is_part_of_the_scene_pass_after_the_badge(self):
        calls = []
        with mock.patch.object(draw, "current", return_value={"hints": [ITEM]}), \
                mock.patch.object(draw, "guarded", side_effect=lambda name, *a: calls.append(name)), \
                mock.patch.object(draw.gpu.state, "depth_test_get", return_value="NONE"), \
                mock.patch.object(draw.gpu.state, "depth_mask_get", return_value=False), \
                mock.patch.object(draw.gpu.state, "blend_set"), \
                mock.patch.object(draw.gpu.state, "depth_test_set"), \
                mock.patch.object(draw.gpu.state, "depth_mask_set"):
            draw.draw_scene(None)
        self.assertIn("hints", calls)
        self.assertLess(calls.index("badge"), calls.index("hints"))


if __name__ == "__main__":
    unittest.main()
