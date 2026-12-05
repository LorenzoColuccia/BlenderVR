import os
import sys
import unittest

import bl
import numpy as np

SOFTWARE_GPU = os.environ.get("VRM_GPU_TESTS") == "1"


@unittest.skipUnless(SOFTWARE_GPU, "set VRM_GPU_TESTS=1 to draw on the software GPU")
class MirrorPlanesOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(bl.ROOT, "tools"))
        import gpu
        import render_mirror
        import render_ring

        gpu.init()
        cls.tool = render_mirror
        cls.obj = render_ring.make_sphere()

    def change(self, on, **kinds):
        plain = self.tool.pixels(self.obj, on, planes=False, lines=False).astype(int)
        drawn = self.tool.pixels(self.obj, on, **kinds).astype(int)
        return (drawn - plain)[::-1, :, :3]

    def mean(self, on, **kinds):
        return self.change(on, **kinds).reshape(-1, 3).mean(axis=0)

    def test_each_plane_tints_the_scene_with_its_axis_colour(self):
        for axis, name in enumerate("XYZ"):
            on = tuple(i == axis for i in range(3))
            found = self.mean(on, lines=False)
            others = [found[i] for i in range(3) if i != axis]
            self.assertTrue(found[axis] > max(others), (name, found))

    def test_a_mirrored_plane_is_stronger_than_the_same_plane_when_off(self):
        strong = self.mean((True, False, False), lines=False)[0]
        faint = self.mean((False, False, False), lines=False)[0]
        self.assertGreater(strong, faint * 2)
        self.assertGreater(faint, 0.0)

    def test_the_axis_lines_are_drawn_in_the_axis_colours(self):
        change = self.change((True, True, True), planes=False)
        y, x = 100, 450
        red, green, blue = change[y, x]
        self.assertTrue(blue > 40 and blue > red and blue > green, (red, green, blue))

    def test_nothing_is_drawn_in_the_far_corners(self):
        change = np.abs(self.change((True, True, True))).sum(axis=2)
        self.assertEqual(int(change[:10, :10].sum()), 0)
        self.assertEqual(int(change[-10:, -10:].sum()), 0)


if __name__ == "__main__":
    unittest.main()
