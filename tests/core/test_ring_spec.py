import unittest

import fakes

from vrmodeler.core import mathx, overlay, ring_spec
from vrmodeler.core.quickmode import INVERT
from vrmodeler.core.session import Session

DOWN = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def ring(sign=None, invert=False, state="ready", strength=None):
    return {"sign": sign, "invert": invert, "state": state, "strength": strength}


class RingSpecTests(unittest.TestCase):
    def test_adding_is_green_and_subtracting_is_red_in_both_states(self):
        for state in ring_spec.STATES:
            red, green, blue, _ = ring_spec.color(ring("add", state=state))
            self.assertTrue(green > red and green > blue, state)
            red, green, blue, _ = ring_spec.color(ring("subtract", state=state))
            self.assertTrue(red > green and red > blue, state)

    def test_a_brush_without_a_direction_keeps_a_neutral_ring(self):
        self.assertEqual(ring_spec.color(ring())[:3], ring_spec.PALETTES["neutral"]["ready"])
        self.assertEqual(ring_spec.color(ring(state="active"))[:3],
                         ring_spec.PALETTES["neutral"]["active"])

    def test_the_ring_of_a_stroke_is_stronger_than_the_ready_one(self):
        for sign in ("add", "subtract", None):
            self.assertNotEqual(ring_spec.color(ring(sign))[:3],
                                ring_spec.color(ring(sign, state="active"))[:3])

    def test_invert_swaps_the_direction_and_tints_the_ones_without(self):
        self.assertEqual(ring_spec.kind(ring("add", invert=True)), "subtract")
        self.assertEqual(ring_spec.kind(ring("subtract", invert=True)), "add")
        self.assertEqual(ring_spec.kind(ring(None, invert=True)), "invert")
        self.assertEqual(ring_spec.kind(ring(None)), "neutral")
        self.assertEqual(ring_spec.kind({"state": "ready"}), "neutral")

    def test_the_halo_follows_the_strength_and_never_vanishes(self):
        self.assertEqual(ring_spec.glow(0.5), 0.5)
        self.assertEqual(ring_spec.glow(1.0), 1.0)
        self.assertEqual(ring_spec.glow(7.0), 1.0)
        self.assertEqual(ring_spec.glow(0.0), ring_spec.MIN_GLOW)
        self.assertEqual(ring_spec.glow(-1.0), ring_spec.MIN_GLOW)
        self.assertEqual(ring_spec.glow(None), ring_spec.MIN_GLOW)
        self.assertEqual(ring_spec.color(ring("add", strength=0.25))[3], 0.25)

    def test_the_overlay_ring_carries_colour_and_halo_together(self):
        brush = {"side": "right", "center": (0.0, 0.0, 0.0), "normal": (0.0, 0.0, 1.0),
                 "radius": 0.1, "state": "ready", "sign": "subtract", "strength": 0.8}
        found = overlay.brush_rings({"brushes": [brush]})
        self.assertEqual(found[0]["color"], ring_spec.PALETTES["subtract"]["ready"] + (0.8,))


class RingInTheViewTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.session = Session(self.scene)
        self.session.prefs.assign("left:b", INVERT)
        self.t = 0

    def step(self, b=0.0, trigger=0.0):
        self.t += 1
        left = fakes.hand_at((0.5, 0.0, 0.5))
        left.b = b
        right = fakes.hand_at((0.0, 0.0, 1.0), rot=DOWN, trigger=trigger)
        self.session.step(fakes.frame(self.t, right=right, left=left))
        return overlay.brush_rings(self.session.view())

    def test_the_view_asks_the_scene_and_the_ring_follows(self):
        self.scene.brush_ring = {"sign": "add", "strength": 0.6}
        self.step()
        found = self.step()
        self.assertEqual(found[0]["color"], ring_spec.PALETTES["add"]["ready"] + (0.6,))
        self.scene.brush_ring = {"sign": "subtract", "strength": 0.3}
        self.assertEqual(self.step()[0]["color"], ring_spec.PALETTES["subtract"]["ready"] + (0.3,))

    def test_holding_invert_turns_green_into_red(self):
        self.scene.brush_ring = {"sign": "add", "strength": 0.5}
        self.step()
        self.assertEqual(self.step(b=1.0)[0]["color"][:3], ring_spec.PALETTES["subtract"]["ready"])
        self.assertEqual(self.step()[0]["color"][:3], ring_spec.PALETTES["add"]["ready"])

    def test_a_stroke_shows_the_stronger_colour_of_the_same_direction(self):
        self.scene.brush_ring = {"sign": "add", "strength": 0.5}
        self.step()
        found = self.step(trigger=0.8)
        self.assertEqual(found[0]["state"], "active")
        self.assertEqual(found[0]["color"][:3], ring_spec.PALETTES["add"]["active"])


if __name__ == "__main__":
    unittest.main()
