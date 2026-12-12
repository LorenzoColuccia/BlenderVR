import os
import sys
import unittest

import bl
import numpy as np

from vrmodeler.blender import blade_draw, clay_volume

SOFTWARE_GPU = os.environ.get("VRM_GPU_TESTS") == "1"
RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
ITEM = {"side": "right", "center": (0.0, -0.3, 0.0), "right": RIGHT, "up": UP, "kind": "sphere",
        "sign": "add", "radius": 0.06, "state": "active", "points": []}


def grown(points, kind="sphere"):
    volume = clay_volume.ClayVolume(kind, 0.06, RIGHT, UP)
    for point in points:
        volume.grow(point)
    volume.settle()
    return volume


class VolumeBatchTests(unittest.TestCase):
    def test_a_volume_without_a_surface_yet_draws_nothing(self):
        volume = clay_volume.ClayVolume("sphere", 0.06, RIGHT, UP)
        volume.grow((0.0, 0.0, 0.0))
        self.assertEqual(blade_draw.batches({"volumes": [volume]}), [])

    def test_the_growing_clay_comes_first_and_hides_the_tip_ghost_of_the_stroke(self):
        volume = grown([(0.0, 0.0, 0.0), (0.1, 0.0, 0.0)])
        found = blade_draw.batches({"volumes": [volume], "shapes": [ITEM]})
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0][2])

    def test_the_ghost_stays_while_the_hand_is_only_aiming_or_erasing(self):
        volume = grown([(0.0, 0.0, 0.0)])
        ready = dict(ITEM, state="ready")
        self.assertEqual(len(blade_draw.batches({"volumes": [], "shapes": [ITEM]})), 1)
        self.assertEqual(len(blade_draw.batches({"volumes": [volume], "shapes": [ready]})), 2)


@unittest.skipUnless(SOFTWARE_GPU, "set VRM_GPU_TESTS=1 to draw on the software GPU")
class VolumeOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(bl.ROOT, "tools"))
        import gpu
        import render_clay

        gpu.init()
        cls.tool = render_clay
        cls.obj = render_clay.make_sphere()
        cls.arc = render_clay.ARC

    def look(self, volume, obj=None):
        return self.tool.pixels(obj, extra={"volumes": [volume]}).astype(int)

    def test_the_growing_clay_covers_pixels_with_a_smooth_gradient(self):
        image = self.look(grown(self.arc))
        covered = image[..., :3].sum(axis=2) > 300
        self.assertGreater(int(covered.sum()), 8000)
        shades = image[..., 0][covered]
        self.assertGreater(int(shades.max() - shades.min()), 25)
        self.assertEqual(int(image[..., 3][covered].min()), 255)

    def test_the_model_in_front_hides_the_clay_behind_it_and_the_clay_in_front_hides_the_model(self):
        behind = grown([(0.0, 0.3, 0.0), (0.05, 0.3, 0.0)])
        front = grown([(0.0, -0.45, 0.0), (0.05, -0.45, 0.0)])
        plain = self.tool.pixels(self.obj).astype(int)
        hidden = self.look(behind, self.obj)
        shown = self.look(front, self.obj)
        self.assertEqual(int(np.abs(hidden - plain).sum(axis=2).max()), 0)
        self.assertGreater(int((np.abs(shown - plain).sum(axis=2) > 60).sum()), 1500)


if __name__ == "__main__":
    bl.register()
    unittest.main()
