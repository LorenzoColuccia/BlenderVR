import unittest

import fakes

from vrmodeler.core import mathx, mirror_rings, overlay, ring_spec
from vrmodeler.core.session import Session

STRAIGHT = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
TURNED = ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
DOWN = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def frame(on=(True, False, False), axes=STRAIGHT, origin=(0.0, 0.0, 0.0)):
    return {"origin": origin, "axes": axes, "size": 0.5, "on": on}


def ring(center=(0.2, 0.1, 0.3), state="ready"):
    return {"center": center, "radius": 0.05, "state": state,
            "color": ring_spec.color({"state": state, "sign": "add", "strength": 0.5})}


class ReflectionTests(unittest.TestCase):
    def test_a_point_is_reflected_across_the_plane_of_the_chosen_axis(self):
        self.assertEqual(mirror_rings.reflect((0.2, 0.1, 0.3), frame(), (0,)), (-0.2, 0.1, 0.3))
        self.assertEqual(mirror_rings.reflect((0.2, 0.1, 0.3), frame(), (1,)), (0.2, -0.1, 0.3))
        self.assertEqual(mirror_rings.reflect((0.2, 0.1, 0.3), frame(), (0, 2)), (-0.2, 0.1, -0.3))

    def test_the_plane_goes_through_the_origin_and_follows_the_object_axes(self):
        moved = frame(origin=(0.0, 3.0, 0.0), axes=TURNED)
        found = mirror_rings.reflect((0.5, 3.4, 1.0), moved, (0,))
        for got, want in zip(found, (0.5, 2.6, 1.0)):
            self.assertAlmostEqual(got, want)
        found = mirror_rings.reflect((0.5, 3.4, 1.0), moved, (1,))
        for got, want in zip(found, (-0.5, 3.4, 1.0)):
            self.assertAlmostEqual(got, want)

    def test_reflecting_twice_gives_the_point_back_and_a_point_on_the_plane_stays(self):
        once = mirror_rings.reflect((0.2, 0.1, 0.3), frame(), (0, 1))
        again = mirror_rings.reflect(once, frame(), (0, 1))
        for got, want in zip(again, (0.2, 0.1, 0.3)):
            self.assertAlmostEqual(got, want)
        self.assertEqual(mirror_rings.reflect((0.0, 0.4, 0.4), frame(), (0,)), (0.0, 0.4, 0.4))

    def test_one_two_and_three_axes_give_one_three_and_seven_places(self):
        self.assertEqual(mirror_rings.subsets((False, False, False)), [])
        self.assertEqual(mirror_rings.subsets((False, True, False)), [(1,)])
        self.assertEqual(len(mirror_rings.subsets((True, True, False))), 3)
        self.assertEqual(len(mirror_rings.subsets((True, True, True))), 7)


class MirroredRingTests(unittest.TestCase):
    def test_a_ring_gets_a_copy_on_the_other_side_with_the_same_size_state_and_hue(self):
        found = mirror_rings.rings([ring()], frame())
        self.assertEqual(len(found), 1)
        copy = found[0]
        self.assertEqual(copy["center"], (-0.2, 0.1, 0.3))
        self.assertEqual((copy["radius"], copy["state"]), (0.05, "ready"))
        self.assertTrue(copy["mirrored"])
        self.assertEqual(copy["color"][:3], ring()["color"][:3])
        self.assertEqual(copy["color"][3], -ring()["color"][3])

    def test_a_ring_on_the_plane_has_no_separate_copy(self):
        self.assertEqual(mirror_rings.rings([ring((0.0, 0.1, 0.3))], frame()), [])
        self.assertEqual(mirror_rings.rings([ring((0.0004, 0.1, 0.3))], frame()), [])

    def test_two_axes_and_two_hands_multiply_the_copies(self):
        both = [ring(), ring((0.3, -0.2, 0.1))]
        self.assertEqual(len(mirror_rings.rings(both, frame((True, True, False)))), 6)
        self.assertEqual(mirror_rings.rings(both, frame((False, False, False))), [])

    def test_the_hue_encoding_keeps_the_strength_and_marks_the_copy(self):
        marked = ring_spec.mirrored((0.1, 0.2, 0.3, 0.7))
        self.assertEqual(marked, (0.1, 0.2, 0.3, -0.7))
        self.assertEqual(ring_spec.mirrored(marked), marked)

    def test_the_overlay_puts_the_real_rings_first_and_the_copies_after(self):
        brush = {"side": "right", "center": (0.2, 0.1, 0.3), "normal": (0.0, 0.0, 1.0),
                 "radius": 0.05, "state": "ready", "sign": "add", "strength": 0.5}
        plain = overlay.brush_rings({"brushes": [brush]})
        self.assertEqual(len(plain), 1)
        self.assertNotIn("mirrored", plain[0])
        found = overlay.brush_rings({"brushes": [brush], "mirror": frame()})
        self.assertEqual(found[0], plain[0])
        self.assertEqual([item.get("mirrored", False) for item in found], [False, True])
        self.assertEqual(overlay.brush_rings({"brushes": [brush], "mirror": None}), plain)


class MirrorInTheViewTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.session = Session(self.scene)
        self.t = 0

    def view(self):
        self.t += 1
        pen = fakes.hand_at((0.3, 0.0, 1.0), rot=DOWN)
        self.session.step(fakes.frame(self.t, right=pen))
        return self.session.view()

    def test_the_view_carries_the_mirror_only_when_an_axis_is_on(self):
        self.scene.mirror = frame((False, False, False))
        self.assertIsNone(self.view()["mirror"])
        self.scene.mirror = frame((True, False, False))
        self.assertEqual(self.view()["mirror"], self.scene.mirror)
        self.scene.mirror = None
        self.assertIsNone(self.view()["mirror"])

    def test_the_ring_has_a_copy_whatever_the_planes_switches_say(self):
        self.scene.mirror = frame((True, False, False))
        self.session.prefs.mirror_axes = False
        self.session.prefs.mirror_halo = False
        view = self.view()
        self.assertEqual(view["mirror_planes"], [])
        self.assertEqual(view["mirror"], self.scene.mirror)
        found = overlay.brush_rings(view)
        self.assertEqual([item.get("mirrored", False) for item in found], [False, True])
        self.assertEqual(found[1]["center"][0], -found[0]["center"][0])

    def test_the_planes_follow_their_two_switches(self):
        self.scene.mirror = frame((True, False, False))
        found = self.view()["mirror_planes"]
        self.assertEqual(found, [dict(self.scene.mirror, fixed=False, halo=True)])
        self.session.prefs.mirror_halo = False
        self.assertEqual(self.view()["mirror_planes"], [])
        self.session.prefs.mirror_axes = True
        self.assertEqual(self.view()["mirror_planes"],
                         [dict(self.scene.mirror, fixed=True, halo=False)])

    def test_the_halo_alone_shows_nothing_while_no_symmetry_is_on(self):
        self.scene.mirror = frame((False, False, False))
        self.assertEqual(self.view()["mirror_planes"], [])
        self.session.prefs.mirror_axes = True
        self.assertEqual(len(self.view()["mirror_planes"]), 1)


if __name__ == "__main__":
    unittest.main()
