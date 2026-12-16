import os
import sys
import unittest
from types import MappingProxyType

import bl
import numpy as np

from vrmodeler.blender import blade_draw
from vrmodeler.core import blade, clay_lines, deform_lines, knife_lines, overlay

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


class ClayBatchTests(unittest.TestCase):
    ITEM = MappingProxyType({"side": "right", "center": (0.0, 0.0, 0.0), "right": (1.0, 0.0, 0.0),
                             "up": (0.0, 1.0, 0.0), "kind": "sphere", "sign": "add", "radius": 0.05,
                             "state": "ready", "points": []})

    def test_the_ghost_is_one_translucent_solid_green_for_add_and_red_for_subtract(self):
        for sign in ("add", "subtract"):
            found = blade_draw.batches({"shapes": [dict(self.ITEM, sign=sign)]})
            self.assertEqual(len(found), 1)
            positions, colors = found[0]
            self.assertEqual(len(positions), len(colors))
            self.assertGreater(len(positions), 100)
            self.assertTrue(all(c[:3] == clay_lines.RGB[sign] for c in colors))
            self.assertEqual({c[3] for c in colors}, {clay_lines.ALPHA["ready"]})

    def test_a_stroke_is_stronger_and_follows_the_points(self):
        points = [(i * 0.01, 0.0, 0.0) for i in range(30)]
        found = blade_draw.batches({"shapes": [dict(self.ITEM, state="active", points=points)]})
        positions, colors = found[0]
        self.assertEqual({c[3] for c in colors}, {clay_lines.ALPHA["active"]})
        self.assertAlmostEqual(max(p[0] for p in positions), 0.29 + 0.05, places=6)


class BallBatchTests(unittest.TestCase):
    BALL = MappingProxyType({"side": "right", "center": (0.0, 0.0, 0.0), "radius": 0.05,
                             "rgb": (0.3, 1.0, 0.4)})

    def test_a_brush_sphere_is_one_very_transparent_ball_in_the_colour_of_the_brush(self):
        found = blade_draw.batches({"balls": [self.BALL]})
        self.assertEqual(len(found), 1)
        positions, colors = found[0]
        self.assertEqual(len(positions), len(colors))
        self.assertGreater(len(positions), 100)
        self.assertTrue(all(c[:3] == self.BALL["rgb"] for c in colors))
        self.assertAlmostEqual(max(c[3] for c in colors), deform_lines.SOFT_ALPHA)
        self.assertLess(deform_lines.SOFT_ALPHA, min(deform_lines.ALPHA.values()))

    def test_deform_spheres_and_brush_spheres_are_drawn_together(self):
        sphere = {"side": "right", "center": (0.0, 0.0, 0.0), "radius": 0.05, "state": "miss"}
        found = blade_draw.batches({"balls": [self.BALL], "spheres": [sphere]})
        self.assertEqual(len(found), 2)


class KnifeBatchTests(unittest.TestCase):
    ITEM = MappingProxyType({"side": "right", "state": "active", "tip": (0.0, 0.0, 0.0),
                             "right": (1.0, 0.0, 0.0), "up": (0.0, 0.0, 1.0), "scale": 1.0,
                             "normal": (0.0, 1.0, 0.0), "closed": False,
                             "path": [(0.1 * i, 0.0, 0.0) for i in range(6)]})

    def test_the_beam_is_one_soft_batch_in_the_knife_colour(self):
        (positions, colors), = blade_draw.batches({"knives": [dict(self.ITEM)]})
        self.assertEqual(len(positions), len(colors))
        self.assertTrue(all(c[:3] == knife_lines.BEAM_RGB for c in colors))
        alphas = [c[3] for c in colors]
        self.assertAlmostEqual(max(alphas), knife_lines.ALPHA["active"])
        self.assertEqual(min(alphas), 0.0)

    def test_nothing_is_drawn_while_the_knife_is_only_aiming_or_has_no_curve_yet(self):
        ready = {**self.ITEM, "state": "ready"}
        started = {**self.ITEM, "path": []}
        self.assertEqual(blade_draw.batches({"knives": [ready, started]}), [])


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

    def test_the_knife_beam_tints_the_screen_where_it_passes(self):
        import render_knife

        view = {"sculpt_target": self.obj.name, "blades": [], "brushes": [],
                "knives": [render_knife.item(render_knife.curve(), "active")]}
        with_beam = render_knife.pixels(self.obj, view).astype(int)
        without = render_knife.pixels(self.obj, dict(view, knives=[])).astype(int)
        changed = np.abs(with_beam - without).sum(axis=2) > 30
        self.assertGreater(int(changed.sum()), 20000)
        bluer = (with_beam[..., 2] - without[..., 2])[changed]
        self.assertGreater(float(bluer.mean()), 0.0)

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
