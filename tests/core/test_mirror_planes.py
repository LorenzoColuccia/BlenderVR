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


class AxesAndHaloTests(unittest.TestCase):
    def kinds(self, found):
        return [alpha for _, alpha, _ in mirror_planes.planes(found)]

    def test_with_both_on_the_active_planes_are_lit_and_the_others_faint(self):
        found = item(on=(True, False, True), fixed=True, halo=True)
        alphas = self.kinds(found)
        self.assertEqual(len(alphas), 3)
        self.assertEqual(alphas, [mirror_planes.PLANE_ALPHA[True], mirror_planes.PLANE_ALPHA[False],
                                  mirror_planes.PLANE_ALPHA[True]])
        self.assertEqual(len(mirror_planes.segments(found)), 6)

    def test_axes_alone_show_all_three_planes_faint_even_where_a_symmetry_is_on(self):
        found = item(on=(True, False, True), fixed=True, halo=False)
        self.assertEqual(self.kinds(found), [mirror_planes.PLANE_ALPHA[False]] * 3)
        for color, ends, depth in mirror_planes.segments(found):
            self.assertIn(color[3], (mirror_planes.LINE_ALPHA[False], mirror_planes.EDGE_ALPHA[False]))

    def test_halo_alone_shows_only_the_planes_of_the_active_symmetries_lit(self):
        found = item(on=(True, False, True), fixed=False, halo=True)
        self.assertEqual(self.kinds(found), [mirror_planes.PLANE_ALPHA[True]] * 2)
        colours = [c for c, _, _ in mirror_planes.planes(found)]
        self.assertEqual(colours, [mirror_planes.AXIS_RGB[0], mirror_planes.AXIS_RGB[2]])
        self.assertEqual(len(mirror_planes.segments(found)), 4)
        for color, _, _ in mirror_planes.segments(found):
            self.assertIn(color[3], (mirror_planes.LINE_ALPHA[True], mirror_planes.EDGE_ALPHA[True]))

    def test_with_both_off_or_nothing_active_there_is_nothing_to_draw(self):
        self.assertEqual(mirror_planes.planes(item(on=(True, True, True), fixed=False, halo=False)), [])
        self.assertEqual(mirror_planes.segments(item(on=(True, True, True), fixed=False, halo=False)), [])
        self.assertEqual(mirror_planes.planes(item(on=(False, False, False), fixed=False, halo=True)), [])

    def test_an_item_without_the_two_flags_draws_as_before(self):
        self.assertEqual(len(mirror_planes.planes(item(on=(True, False, False)))), 3)


class MirrorSettingTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.scene.mirror = item(on=(True, True, False))

    def test_by_default_the_halo_is_on_the_axes_are_off_and_the_active_planes_show(self):
        self.assertFalse(self.session.prefs.mirror_axes)
        self.assertTrue(self.session.prefs.mirror_halo)
        self.step()
        self.assertEqual(self.session.view()["mirror_planes"],
                         [dict(self.scene.mirror, fixed=False, halo=True)])

    def test_no_symmetry_and_no_axes_shows_nothing(self):
        self.scene.mirror = item(on=(False, False, False))
        self.step()
        self.assertEqual(self.session.view()["mirror_planes"], [])

    def test_the_two_toggles_in_settings_work_and_save(self):
        self.step()
        self.click("ptab:Settings")
        items = self.items()
        self.assertEqual((items["showaxes"].on, items["showhalo"].on), (False, True))
        self.assertNotIn("showplanes", items)
        self.click("showaxes")
        self.assertTrue(self.session.prefs.mirror_axes)
        self.assertTrue(self.scene.preferences["mirror_axes"])
        self.assertEqual(self.session.view()["mirror_planes"][0]["fixed"], True)
        self.click("showhalo")
        self.assertFalse(self.session.prefs.mirror_halo)
        self.assertFalse(self.scene.preferences["mirror_halo"])
        self.assertEqual(self.session.view()["mirror_planes"][0]["halo"], False)
        self.click("showaxes")
        self.assertEqual(self.session.view()["mirror_planes"], [])

    def test_without_an_object_there_are_no_planes_even_when_on(self):
        self.session.prefs.mirror_axes = True
        self.scene.mirror = None
        self.step()
        self.assertEqual(self.session.view()["mirror_planes"], [])

    def test_the_preferences_survive_a_reload_and_bad_values_are_ignored(self):
        prefs = shortcuts.Preferences({"mirror_axes": True, "mirror_halo": False})
        self.assertEqual((prefs.mirror_axes, prefs.mirror_halo), (True, False))
        again = shortcuts.Preferences(prefs.to_dict())
        self.assertEqual((again.mirror_axes, again.mirror_halo), (True, False))
        bad = shortcuts.Preferences({"mirror_axes": 0, "mirror_halo": 0})
        self.assertEqual((bad.mirror_axes, bad.mirror_halo), (False, False))
        fresh = shortcuts.Preferences(None)
        self.assertEqual((fresh.mirror_axes, fresh.mirror_halo), (False, True))

    def test_the_old_planes_switch_keeps_the_planes_it_showed(self):
        old = shortcuts.Preferences({"mirror_planes": True})
        self.assertEqual((old.mirror_axes, old.mirror_halo), (True, True))
        self.assertNotIn("mirror_planes", old.to_dict())
        self.assertFalse(shortcuts.Preferences({"mirror_planes": False}).mirror_axes)
        self.assertFalse(shortcuts.Preferences({"mirror_planes": True, "mirror_axes": False}).mirror_axes)


if __name__ == "__main__":
    unittest.main()
