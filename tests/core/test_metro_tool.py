import unittest

import fakes

from vrmodeler.core import mathx, metro_lines, metro_spec, overlay
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import METRO

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def hand(x=0.0, y=0.0, trigger=0.0, **kwargs):
    return fakes.hand_at((x, y, 1.0), rot=LEVEL, trigger=trigger, **kwargs)


class MetroToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 0.5
        self.buzz, self.notes = [], []
        self.session = Session(self.scene, haptics=lambda *args: self.buzz.append(args))
        self.session.metro.note = lambda kind, data: self.notes.append((kind, data))
        self.session.tool_state.choose(METRO)
        self.t = 0

    def step(self, right=None, left=None):
        self.t += 1
        return self.session.step(fakes.frame(self.t, right=right, left=left))

    def rulers(self):
        return self.session.tool_state.rulers

    def measure(self, start, end):
        self.step(hand(*start))
        self.step(hand(*start, trigger=0.9))
        self.step(hand(*end, trigger=0.9))
        self.step(hand(*end))

    def test_the_tip_sits_on_the_surface_and_is_free_in_the_air(self):
        self.step(hand(0.1, 0.05))
        tip = self.session.view()["tips"][0]
        self.assertEqual(tip["state"], "surface")
        self.assertLess(mathx.distance(tip["point"], (0.1, 0.05, 0.5)), 1e-9)
        self.scene.hit_distance = None
        self.step(hand(0.1, 0.05))
        tip = self.session.view()["tips"][0]
        self.assertEqual(tip["state"], "free")
        self.assertLess(mathx.distance(tip["point"], (0.1, 0.05, 1.0 - metro_spec.FREE_REACH)), 1e-9)

    def test_press_drag_release_keeps_a_ruler_between_the_two_points(self):
        self.measure((0.0, 0.0), (0.1, 0.0))
        self.assertEqual(len(self.rulers()), 1)
        ruler = self.rulers()[0]
        self.assertLess(mathx.distance(ruler["a"], (0.0, 0.0, 0.5)), 1e-9)
        self.assertLess(mathx.distance(ruler["b"], (0.1, 0.0, 0.5)), 1e-9)
        view = self.session.view()
        self.assertEqual([r["state"] for r in view["rulers"]], ["done"])
        self.assertEqual([t["text"] for t in view["tags"]], ["10.0 cm"])

    def test_while_dragging_the_live_ruler_follows_the_hand(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(hand(0.05, trigger=0.9))
        view = self.session.view()
        self.assertEqual([r["state"] for r in view["rulers"]], ["live"])
        self.assertEqual(view["tags"][0]["text"], "5.0 cm")
        self.step(hand(0.08, 0.06, trigger=0.9))
        self.assertEqual(self.session.view()["tags"][0]["text"], "10.0 cm")
        self.assertEqual(self.rulers(), [])
        self.assertEqual(self.session.view()["tips"], [])

    def test_the_label_sits_at_the_middle_with_the_navigation_scale(self):
        self.measure((0.0, 0.0), (0.1, 0.0))
        pose = self.session.view()["tags"][0]["pose"]
        self.assertAlmostEqual(pose[0][0], 0.05, places=6)
        self.assertEqual(pose[2], 1.0)

    def test_a_tiny_drag_is_an_accidental_click_and_leaves_nothing(self):
        self.measure((0.0, 0.0), (0.0005, 0.0))
        self.assertEqual(self.rulers(), [])
        self.assertEqual(self.session.metro.dropped, 1)
        self.assertEqual(self.notes, [])

    def test_the_navigation_scale_goes_to_the_marks(self):
        nav = (mathx.IDENTITY_POSE[0], mathx.IDENTITY_POSE[1], 4.0)
        self.t += 1
        self.session.step(fakes.Frame(t=self.t, right=hand(0.0), nav=nav))
        self.assertEqual(self.session.metro.scale, 4.0)
        self.assertEqual(self.session.view()["tips"][0]["scale"], 4.0)

    def test_only_the_last_few_rulers_are_kept(self):
        for index in range(metro_spec.MAX_RULERS + 3):
            self.measure((0.0, 0.0), (0.01 * (index + 1), 0.0))
        rulers = self.rulers()
        self.assertEqual(len(rulers), metro_spec.MAX_RULERS)
        last = mathx.distance(rulers[-1]["a"], rulers[-1]["b"])
        self.assertAlmostEqual(last, 0.01 * (metro_spec.MAX_RULERS + 3), places=6)

    def test_losing_the_hand_while_measuring_drops_the_live_ruler(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(fakes.Hand())
        self.assertIsNone(self.session.metro.stroke)
        self.assertEqual(self.rulers(), [])

    def test_the_trigger_is_taken_only_with_the_metro_tool(self):
        self.session.tool_state.choose("brush")
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(hand(0.1, trigger=0.9))
        self.step(hand(0.1))
        self.assertEqual(self.rulers(), [])
        self.assertEqual(self.session.view()["tips"], [])

    def test_the_rulers_stay_visible_with_another_sculpt_tool_but_not_in_other_modes(self):
        self.measure((0.0, 0.0), (0.1, 0.0))
        self.session.tool_state.choose("brush")
        self.step(hand(0.0))
        self.assertEqual(len(self.session.view()["rulers"]), 1)
        self.assertEqual(self.session.view()["tips"], [])
        self.scene.sculpt_object = None
        self.step(hand(0.0))
        self.assertEqual(self.session.view()["rulers"], [])
        self.assertEqual(len(self.rulers()), 1)

    def test_a_finished_ruler_buzzes_and_is_noted_with_its_length(self):
        self.measure((0.0, 0.0), (0.0, 0.123))
        self.assertEqual(self.notes, [("metro", {"length_cm": 12.3})])
        self.assertTrue(any(call[1] == 0.4 for call in self.buzz))

    def test_the_length_text_uses_centimetres_and_metres(self):
        self.assertEqual(metro_spec.length_text(0.123), "12.3 cm")
        self.assertEqual(metro_spec.length_text(0.004), "0.4 cm")
        self.assertEqual(metro_spec.length_text(0.9996), "1.00 m")
        self.assertEqual(metro_spec.length_text(1.25), "1.25 m")


class MetroLinesTests(unittest.TestCase):
    def test_a_ruler_is_a_segment_with_a_cross_at_each_end(self):
        item = {"a": (0.0, 0.0, 0.0), "b": (0.1, 0.0, 0.0), "state": "done", "scale": 2.0}
        points = metro_lines.lines(item)
        self.assertEqual(points[:2], [(0.0, 0.0, 0.0), (0.1, 0.0, 0.0)])
        self.assertEqual(len(points), 2 + 6 + 6)
        size = metro_lines.SIZE * 2.0
        self.assertAlmostEqual(points[2][0], -size)
        self.assertAlmostEqual(points[3][0], size)

    def test_the_overlay_draws_rulers_and_tips_in_their_colours(self):
        view = {"frame": fakes.frame(1), "held": {}, "ray": {}, "near": {},
                "rulers": [{"a": (0.0, 0.0, 0.0), "b": (0.1, 0.0, 0.0), "state": "live", "scale": 1.0}],
                "tips": [{"point": (0.0, 0.0, 0.0), "state": "free", "scale": 1.0}]}
        found = [(color, len(coords)) for color, coords, _ in overlay.segments(view)]
        self.assertIn((metro_lines.COLORS["live"], 14), found)
        self.assertIn((metro_lines.COLORS["free"], 6), found)


if __name__ == "__main__":
    unittest.main()
