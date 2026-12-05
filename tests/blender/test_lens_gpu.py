import os
import sys
import unittest

import bl
import numpy as np
from mathutils import Vector

SOFTWARE_GPU = os.environ.get("VRM_GPU_TESTS") == "1"
MIN_CHANGE = 30


@unittest.skipUnless(SOFTWARE_GPU, "set VRM_GPU_TESTS=1 to draw on the software GPU")
class LensOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(bl.ROOT, "tools"))
        import gpu
        import render_lens

        from vrmodeler.blender import lens
        gpu.init()
        cls.tool, cls.lens = render_lens, lens
        cls.obj = render_lens.make_mesh("triangles")

    @classmethod
    def tearDownClass(cls):
        cls.lens.release()

    def setUp(self):
        self.lens.forget()

    def tearDown(self):
        self.tool.EYE = Vector((0.0, -0.9, 0.25))

    def view(self, size="medium", *brushes):
        return {"sculpt_target": self.obj.name, "lens": size,
                "brushes": list(brushes) or [self.tool.brush()]}

    def change(self, view):
        plain = self.tool.pixels(self.obj, view, draw_lens=False).astype(int)
        drawn = self.tool.pixels(self.obj, view).astype(int)
        return np.abs(drawn - plain).sum(axis=2), drawn - plain

    def test_the_shader_compiles(self):
        self.assertIsNotNone(self.lens.shader())
        self.assertEqual(self.lens.STATE["failed"], "")

    def test_the_grid_shows_up_around_the_tip_and_stays_inside_the_lens(self):
        change, delta = self.change(self.view())
        rows, cols = np.nonzero(change > MIN_CHANGE)
        self.assertGreater(len(rows), 3000)
        self.assertLess(len(rows), 30000)
        x, y = self.tool.screen(self.tool.TIP)
        self.assertLess(np.hypot(cols - x, rows - y).max(), 150.0)
        mean = delta[change > MIN_CHANGE].mean(axis=0)
        self.assertGreater(mean[2], mean[0] + 40.0)
        self.assertGreater(mean[1], mean[0] + 40.0)

    def test_a_bigger_lens_covers_more_of_the_surface(self):
        small = (self.change(self.view("small"))[0] > MIN_CHANGE).sum()
        large = (self.change(self.view("large"))[0] > MIN_CHANGE).sum()
        self.assertGreater(large, small * 1.8)

    def test_the_lens_is_not_drawn_when_it_is_off(self):
        self.assertEqual(self.change(self.view("off"))[0].max(), 0)

    def test_two_hands_light_two_places(self):
        left = self.tool.brush((-0.12, -0.27, -0.08), 0.02)
        right = self.tool.brush((0.12, -0.27, 0.08), 0.02)
        change = self.change(self.view("large", dict(left, side="left"), right))[0]
        for tip in ((-0.12, -0.27, -0.08), (0.12, -0.27, 0.08)):
            x, y = self.tool.screen(tip)
            window = change[int(y) - 40:int(y) + 40, int(x) - 40:int(x) + 40]
            self.assertGreater((window > MIN_CHANGE).sum(), 300, tip)

    def test_the_far_side_of_the_object_stays_hidden_behind_the_near_side(self):
        self.tool.EYE = Vector((0.0, 0.9, 0.25))
        self.assertEqual(self.change(self.view("large"))[0].max(), 0)

    def test_from_far_away_the_lines_are_too_fine_to_draw(self):
        self.tool.EYE = Vector((0.0, -9.0, 2.5))
        self.assertLess(self.change(self.view("large"))[0].max(), MIN_CHANGE)


if __name__ == "__main__":
    unittest.main()
