import os
import sys
import unittest

import bl
import numpy as np

from vrmodeler.blender import blade_draw
from vrmodeler.core import blade, overlay

SOFTWARE_GPU = os.environ.get("VRM_GPU_TESTS") == "1"
SHAPE = {"side": "right", "state": "ready", "origin": (0.0, 0.0, 0.0), "forward": (0.0, -1.0, 0.0),
         "up": (0.0, 0.0, 1.0), "normal": (1.0, 0.0, 0.0), "length": blade.LENGTH,
         "half_height": blade.HALF_HEIGHT, "scale": 1.0}


class BladeBatchTests(unittest.TestCase):
    def test_nothing_is_drawn_without_blades(self):
        self.assertEqual(blade_draw.batches({}), [])
        self.assertEqual(blade_draw.batches({"blades": []}), [])

    def test_each_blade_is_one_sheet_in_its_state_colour_with_a_soft_alpha(self):
        found = blade_draw.batches({"blades": [SHAPE, dict(SHAPE, state="armed")]})
        self.assertEqual(len(found), 2)
        for (positions, colors), state in zip(found, ("ready", "armed")):
            self.assertEqual(len(positions), len(colors))
            rgb = overlay.COLORS["blade_" + state][:3]
            self.assertTrue(all(c[:3] == rgb for c in colors))
            alphas = [c[3] for c in colors]
            self.assertAlmostEqual(max(alphas), blade.ALPHA[state])
            self.assertEqual(min(alphas), 0.0)


@unittest.skipUnless(SOFTWARE_GPU, "set VRM_GPU_TESTS=1 to draw on the software GPU")
class CutOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(bl.ROOT, "tools"))
        import gpu
        import render_cut

        gpu.init()
        cls.tool = render_cut
        cls.obj = render_cut.make_sphere()

    def view(self, state="ready"):
        return {"sculpt_target": self.obj.name, "blades": [self.tool.shape(state)], "brushes": []}

    def test_the_surface_shader_compiles(self):
        from vrmodeler.blender import surface
        self.assertIsNotNone(surface.shader())
        self.assertEqual(surface.STATE["failed"], "")

    def test_the_model_shows_a_bright_band_where_the_plane_crosses_it(self):
        image = self.tool.pixels(self.obj, self.view(), sheet=False).astype(int)
        yellow = (image[..., 0] > 220) & (image[..., 1] > 170) & (image[..., 2] < 110)
        self.assertGreater(yellow.sum(), 800)
        plain = self.tool.pixels(self.obj, {"sculpt_target": self.obj.name, "blades": [],
                                            "brushes": []}, sheet=False).astype(int)
        self.assertEqual(int(((plain[..., 0] > 220) & (plain[..., 2] < 110)).sum()), 0)

    def test_the_band_is_at_least_a_few_pixels_wide_and_has_a_glow(self):
        mid = self.tool.HEIGHT // 2
        image = self.tool.pixels(self.obj, self.view(), sheet=False).astype(int)
        plain = self.tool.pixels(self.obj, self.view(), sheet=False, band=False).astype(int)
        yellow = (image[..., 0] > 220) & (image[..., 1] > 170) & (image[..., 2] < 110)
        row = np.nonzero(yellow[mid])[0]
        self.assertGreaterEqual(len(row), 3)
        change = np.abs(image - plain).sum(axis=2)[mid]
        for edge, sign in ((row.min(), -1), (row.max(), 1)):
            near = change[edge + sign * 7]
            far = change[edge + sign * 60]
            self.assertGreater(int(near), int(far) + 8)

    def test_the_sheet_fades_out_without_a_hard_edge(self):
        with_sheet = self.tool.pixels(self.obj, self.view(), band=False, body=False).astype(int)
        without = self.tool.pixels(self.obj, self.view(), sheet=False, band=False,
                                   body=False).astype(int)
        change = np.abs(with_sheet - without).sum(axis=2)
        self.assertGreater(int((change > 6).sum()), 5000)
        steps = max(np.abs(np.diff(change, axis=0)).max(), np.abs(np.diff(change, axis=1)).max())
        self.assertLess(int(steps), 25)


if __name__ == "__main__":
    unittest.main()
