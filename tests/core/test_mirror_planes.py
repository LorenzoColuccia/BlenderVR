import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import mathx, mirror_planes, overlay, shortcuts

TURNED = ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
STRAIGHT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def item(axes=STRAIGHT, on=(True, False, False), size=0.5, origin=(0.0, 1.0, 0.0), **extra):
    return dict({"origin": origin, "axes": axes, "size": size, "on": on}, **extra)


class PlaneGeometryTests(unittest.TestCase):
    def test_every_plane_is_perpendicular_to_its_axis_and_centred_on_the_origin(self):
        for axes in (STRAIGHT, TURNED):
            found = item(axes)
            for axis in range(3):
                points = [p for p, _ in mirror_planes.triangles(found, axis)]
                self.assertTrue(points)
                for point in points:
                    offset = mathx.sub(point, found["origin"])
                    self.assertAlmostEqual(mathx.dot(offset, axes[axis]), 0.0, places=6)
                    self.assertLessEqual(max(abs(v) for v in offset), found["size"] + 1e-6)

    def test_the_plane_fades_to_nothing_at_the_edge_and_is_solid_in_the_middle(self):
        weights = [w for _, w in mirror_planes.triangles(item(), 0)]
        self.assertEqual(max(weights), 1.0)
        self.assertEqual(min(weights), 0.0)

    def test_a_mirrored_axis_has_a_stronger_plane_and_line(self):
        planes = mirror_planes.planes(item(on=(True, False, True)))
        alphas = [alpha for _, alpha, _ in planes]
        self.assertEqual(alphas[0], alphas[2])
        self.assertGreater(alphas[0], alphas[1] * 3)
        lines = mirror_planes.segments(item(on=(True, False, True)))
        self.assertGreater(lines[0][0][3], lines[1][0][3])

    def test_the_planes_use_blender_axis_colours_x_red_y_green_z_blue(self):
        rgb = [color for color, _, _ in mirror_planes.planes(item())]
        self.assertTrue(rgb[0][0] > rgb[0][1] and rgb[0][0] > rgb[0][2])
        self.assertTrue(rgb[1][1] > rgb[1][0] and rgb[1][1] > rgb[1][2])
        self.assertTrue(rgb[2][2] > rgb[2][0] and rgb[2][2] > rgb[2][1])
        custom = ((0.1, 0.2, 0.3), (0.4, 0.5, 0.6), (0.7, 0.8, 0.9))
        self.assertEqual([c for c, _, _ in mirror_planes.planes(item(colors=custom))],
                         list(custom))

    def test_the_axes_are_lines_through_the_origin_a_bit_longer_than_the_planes(self):
        lines = mirror_planes.segments(item(TURNED, size=0.5))
        self.assertEqual(len(lines), 6)
        for axis, (color, ends, depth) in enumerate(lines[:3]):
            self.assertEqual(len(color), 4)
            self.assertFalse(depth)
            middle = mathx.mul(mathx.add(*ends), 0.5)
            self.assertEqual([round(v, 6) for v in middle], [0.0, 1.0, 0.0])
            self.assertAlmostEqual(mathx.length(mathx.sub(ends[1], ends[0])),
                                   2 * 0.5 * mirror_planes.PAD, places=6)
            direction = mathx.normalize(mathx.sub(ends[1], ends[0]))
            self.assertAlmostEqual(mathx.dot(direction, TURNED[axis]), 1.0, places=6)

    def test_every_plane_has_a_crisp_square_edge_on_its_own_plane(self):
        found = item(TURNED, on=(True, False, False))
        lines = mirror_planes.segments(found)
        for axis, (color, points, depth) in enumerate(lines[3:]):
            self.assertEqual(len(points), 8)
            self.assertFalse(depth)
            for point in points:
                offset = mathx.sub(point, found["origin"])
                self.assertAlmostEqual(mathx.dot(offset, TURNED[axis]), 0.0, places=6)
                self.assertAlmostEqual(max(abs(v) for v in offset), found["size"], places=6)
        self.assertGreater(lines[3][0][3], lines[4][0][3])

    def test_the_size_follows_the_object_with_a_floor(self):
        self.assertEqual(mirror_planes.size_of((0.01, 0.02, 0.03)), mirror_planes.MIN_SIZE)
        self.assertAlmostEqual(mirror_planes.size_of((1.0, 2.0, 0.5)), 2.0 * mirror_planes.EXTENT)

    def test_the_lines_join_the_other_overlay_lines(self):
        view = {"frame": fakes.frame(0), "held": {}, "ray": {}, "near": {},
                "mirror_planes": [item()]}
        found = overlay.segments(view)
        self.assertEqual(len(found), 6)
        self.assertEqual(overlay.segments(dict(view, mirror_planes=[])), [])


class MirrorSettingTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.scene.mirror = item(on=(True, True, False))

    def test_off_by_default_and_the_view_shows_nothing(self):
        self.assertFalse(self.session.prefs.mirror_planes)
        self.step()
        self.assertEqual(self.session.view()["mirror_planes"], [])

    def test_the_toggle_in_settings_turns_the_planes_on_and_saves_it(self):
        self.step()
        self.click("ptab:Settings")
        self.assertIn("showplanes", self.items())
        self.click("showplanes")
        self.assertTrue(self.session.prefs.mirror_planes)
        self.assertTrue(self.scene.preferences["mirror_planes"])
        self.assertEqual(self.session.view()["mirror_planes"], [self.scene.mirror])
        self.click("showplanes")
        self.assertEqual(self.session.view()["mirror_planes"], [])
        self.assertFalse(self.scene.preferences["mirror_planes"])

    def test_without_an_object_there_are_no_planes_even_when_on(self):
        self.session.prefs.mirror_planes = True
        self.scene.mirror = None
        self.step()
        self.assertEqual(self.session.view()["mirror_planes"], [])

    def test_the_preference_survives_a_reload_and_bad_values_are_ignored(self):
        prefs = shortcuts.Preferences({"mirror_planes": True})
        self.assertTrue(prefs.mirror_planes)
        self.assertTrue(shortcuts.Preferences(prefs.to_dict()).mirror_planes)
        self.assertFalse(shortcuts.Preferences({"mirror_planes": 0}).mirror_planes)
        self.assertFalse(shortcuts.Preferences(None).mirror_planes)


if __name__ == "__main__":
    unittest.main()
