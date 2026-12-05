import os
import sys
import unittest

import bl
import numpy as np

from vrmodeler.blender import surface

SOFTWARE_GPU = os.environ.get("VRM_GPU_TESTS") == "1"
CENTRE = (455, 450)


@unittest.skipUnless(SOFTWARE_GPU, "set VRM_GPU_TESTS=1 to draw on the software GPU")
class RingOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(bl.ROOT, "tools"))
        import gpu
        import render_ring

        gpu.init()
        cls.tool = render_ring
        cls.obj = render_ring.make_sphere()

    def image(self, name=None):
        brush = self.tool.CASES[name] if name else None
        raw = np.array(self.tool.pixels(self.obj, brush), dtype=np.int32)
        return raw.reshape(self.tool.HEIGHT, self.tool.WIDTH, 4)[::-1]

    def difference(self, name):
        return self.image(name)[:, :, :3] - self.image()[:, :, :3]

    def centre(self, name):
        y, x = CENTRE
        return self.difference(name)[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3).mean(axis=0)

    def test_both_programs_compile(self):
        self.image("add")
        self.assertEqual(surface.STATE["failed"], "")
        self.assertEqual(surface.RING["failed"], "")
        self.assertIsNotNone(surface.RING["shader"])

    def test_adding_tints_the_inside_green_and_subtracting_red(self):
        red, green, blue = self.centre("add")
        self.assertTrue(green > 20 and green > red + 20 and green > blue + 20, (red, green, blue))
        red, green, blue = self.centre("subtract")
        self.assertTrue(red > 20 and red > green + 20 and red > blue + 20, (red, green, blue))

    def test_the_halo_grows_with_the_strength(self):
        weak = self.centre("add_weak")
        strong = self.centre("add")
        self.assertGreater(strong[1] - strong[0], weak[1] - weak[0] + 10)
        self.assertGreater(abs(weak).sum(), 0)

    def test_the_halo_is_at_the_centre_and_not_at_the_edge_of_the_disc(self):
        change = np.abs(self.difference("add")).sum(axis=2)
        y, x = CENTRE
        self.assertGreater(change[y, x], 40)
        self.assertGreater(change[y, x], change[y, x + 100] + 20)

    def test_nothing_outside_the_ring_changes(self):
        change = np.abs(self.difference("add")).sum(axis=2)
        self.assertEqual(int(change[:60, :].sum()), 0)
        self.assertEqual(int(change[:, :120].sum()), 0)


if __name__ == "__main__":
    unittest.main()
