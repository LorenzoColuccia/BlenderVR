import os
import sys
import unittest

import bl
import numpy as np

from vrmodeler.blender import (
    blade_draw,
    panel_draw,
    place_ghost,
    prim_icons,
    primitive_mesh,
)
from vrmodeler.blender.place_ops import LABELS

SOFTWARE_GPU = os.environ.get("VRM_GPU_TESTS") == "1"
LEVEL = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def item(kind="cube", sign="add", state="ready", center=(1.0, 2.0, 3.0), size=2.0):
    return {"side": "right", "kind": kind, "sign": sign, "center": center, "axes": LEVEL,
            "size": size, "state": state}


class IconTests(unittest.TestCase):
    def test_every_shape_has_an_icon_inside_the_unit_square(self):
        for kind in LABELS:
            points, colors = prim_icons.triangles(kind)
            self.assertTrue(points and len(points) % 3 == 0, kind)
            self.assertEqual(len(points), len(colors), kind)
            array = np.array(points)
            self.assertGreaterEqual(array.min(), 0.0, kind)
            self.assertLessEqual(array.max(), 1.0, kind)
            self.assertTrue(all(c[3] == 1.0 and 0.0 < max(c[:3]) <= 1.0 for c in colors), kind)

    def test_the_icons_are_all_different_from_each_other(self):
        shapes = {kind: tuple(prim_icons.triangles(kind)[0][:60]) for kind in LABELS}
        self.assertEqual(len(set(shapes.values())), len(LABELS))

    def test_the_icons_fill_most_of_the_tile_without_touching_the_edge(self):
        for kind in LABELS:
            array = np.array(prim_icons.triangles(kind)[0])
            span = (array.max(axis=0) - array.min(axis=0)).max()
            self.assertAlmostEqual(float(span), prim_icons.FILL, places=3, msg=kind)

    def test_closed_shapes_show_only_the_faces_that_look_at_us_and_planes_both(self):
        cube = prim_icons.triangles("cube")[0]
        self.assertEqual(len(cube) // 3, 3 * 2)
        self.assertEqual(len(prim_icons.triangles("plane")[0]) // 3, 2)

    def test_lit_faces_are_brighter_than_the_ones_in_shade(self):
        shades = sorted({round(c[0], 3) for c in prim_icons.triangles("cube")[1]})
        self.assertEqual(len(shades), 3)
        self.assertGreater(shades[-1], shades[0] + 0.1)

    def test_an_unknown_shape_has_no_icon(self):
        self.assertIsNone(prim_icons.triangles("teapot"))

    def test_the_panel_asks_for_these_icons_by_the_prim_kind(self):
        self.assertIs(panel_draw.VECTOR_ICONS["prim"], prim_icons.triangles)
        self.assertIn("tool", panel_draw.VECTOR_ICONS)


class GhostTests(unittest.TestCase):
    def test_the_ghost_is_the_shape_moved_and_scaled_in_the_world(self):
        positions, colors = place_ghost.batch(item())
        array = np.array(positions)
        self.assertEqual(len(array), len(colors))
        self.assertEqual(len(array), 3 * len(primitive_mesh.mesh("cube")[1]))
        np.testing.assert_allclose(array.min(axis=0), (0.0, 1.0, 2.0), atol=1e-5)
        np.testing.assert_allclose(array.max(axis=0), (2.0, 3.0, 4.0), atol=1e-5)

    def test_add_is_green_and_subtract_is_red(self):
        add = np.array(place_ghost.batch(item(sign="add"))[1])
        sub = np.array(place_ghost.batch(item(sign="subtract"))[1])
        self.assertTrue(add[:, 1].min() > add[:, 0].max())
        self.assertTrue(sub[:, 0].min() > sub[:, 1].max())

    def test_the_ghost_is_see_through_and_stronger_for_a_moment_when_placed(self):
        ready = place_ghost.batch(item(state="ready"))[1][0][3]
        placed = place_ghost.batch(item(state="placed"))[1][0][3]
        self.assertTrue(0.1 < ready < placed < 1.0)

    def test_the_faces_are_shaded_to_show_the_form(self):
        colors = np.array(place_ghost.batch(item("uv_sphere"))[1])
        self.assertGreater(colors[:, 0].max() - colors[:, 0].min(), 0.05)

    def test_the_ghost_goes_into_the_translucent_batches_with_the_other_overlays(self):
        found = blade_draw.batches({"places": [item(), item("cone", "subtract")]})
        self.assertEqual(len(found), 2)
        self.assertEqual(blade_draw.batches({"places": []}), [])

    def test_an_unknown_shape_adds_no_batch(self):
        self.assertEqual(blade_draw.batches({"places": [item("teapot")]}), [])


@unittest.skipUnless(SOFTWARE_GPU, "set VRM_GPU_TESTS=1 to draw on the software GPU")
class GhostOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(bl.ROOT, "tools"))
        import gpu
        import render_place
        import render_ring

        gpu.init()
        cls.tool = render_place
        cls.obj = render_ring.make_sphere()

    def change(self, items):
        plain = self.tool.pixels(self.obj, []).astype(int)
        drawn = self.tool.pixels(self.obj, items).astype(int)
        return (drawn - plain)[::-1, :, :3]

    def mean(self, items):
        found = self.change(items)
        touched = np.abs(found).sum(axis=2) > 0
        return found[touched].mean(axis=0), int(touched.sum())

    def test_an_add_ghost_tints_the_screen_green_and_a_subtract_ghost_red(self):
        green, count = self.mean([self.tool.item("cube", "add")])
        red, _ = self.mean([self.tool.item("cube", "subtract")])
        self.assertGreater(count, 500)
        self.assertTrue(green[1] > green[0] and green[1] > green[2], green)
        self.assertTrue(red[0] > red[1] and red[0] > red[2], red)

    def test_the_placed_flash_is_stronger_than_the_ready_ghost(self):
        ready = np.abs(self.change([self.tool.item("cube", "add")])).sum()
        placed = np.abs(self.change([self.tool.item("cube", "add", "placed")])).sum()
        self.assertGreater(placed, ready * 1.5)

    def test_every_shape_draws_something(self):
        for kind in self.tool.KINDS:
            _, count = self.mean([self.tool.item(kind, "subtract", center=(0.25, -0.3, 0.1))])
            self.assertGreater(count, 100, kind)


if __name__ == "__main__":
    unittest.main()
