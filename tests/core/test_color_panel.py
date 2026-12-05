import unittest

import fakes
from test_interface import UiSession, overlapping

from vrmodeler.core import color_spec, frame_layout, mathx, panel
from vrmodeler.core.session import Session

RED = color_spec.from_hex("#D93636")
LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


class ColorPanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.scene.paint = {"color": RED, "show": False}

    def open(self):
        self.step()
        self.step()

    def test_no_card_without_a_paint_brush(self):
        self.scene.paint = None
        self.open()
        self.assertNotIn("color-now", self.items())
        self.assertNotIn("colorfill", self.items())

    def test_the_card_shows_the_colour_the_sliders_and_the_palette(self):
        self.open()
        items = self.items()
        self.assertEqual(items["color-now"].label, "#D93636")
        self.assertEqual(items["color-now"].kind, "swatch")
        self.assertEqual(items["color-hex"].label, "Color #D93636")
        hue, sat, val = color_spec.to_hsv(RED)
        self.assertEqual(items["color_h"].label, f"Hue {round(hue * 360)}")
        self.assertEqual(items["color_s"].label, f"Sat {round(sat * 100)}%")
        self.assertAlmostEqual(items["color_v"].value, val)
        for index, code in enumerate(color_spec.PALETTE):
            self.assertEqual(items[f"color:{index}"].label, code)
            self.assertEqual(items[f"color:{index}"].kind, "swatch")
        self.assertEqual([i for i in range(12) if items[f"color:{i}"].on], [3])
        self.assertFalse(items["colorshow"].on)

    def test_a_swatch_sets_the_colour_and_the_sliders_follow(self):
        self.open()
        self.click("color:8")
        self.assertEqual(self.scene.paint_calls[-1], ("color", color_spec.from_hex("#3366D9")))
        self.assertEqual(self.session.tool_state.color_hsv, color_spec.to_hsv(color_spec.from_hex("#3366D9")))
        self.step()
        items = self.items()
        self.assertEqual(items["color-now"].label, "#3366D9")
        self.assertTrue(items["color:8"].on)
        self.assertFalse(items["color:3"].on)
        self.assertEqual(self.scene.undo_steps, [])

    def test_dragging_a_slider_changes_one_channel_and_keeps_the_others(self):
        self.open()
        _, sat, val = color_spec.to_hsv(RED)
        self.click("color_h", 0.5)
        _, rgb = self.scene.paint_calls[-1]
        found = color_spec.to_hsv(rgb)
        self.assertAlmostEqual(found[0], 0.5, delta=0.03)
        self.assertAlmostEqual(found[1], sat, places=5)
        self.assertAlmostEqual(found[2], val, places=5)
        self.step()
        self.assertTrue(self.items()["color_h"].label.startswith("Hue "))

    def test_the_hue_survives_a_drag_down_to_grey(self):
        self.open()
        self.click("color_h", 0.25)
        self.click("color_s", 0.01)
        self.click("color_s", 0.9)
        found = color_spec.to_hsv(self.scene.paint["color"])
        self.assertAlmostEqual(found[0], 0.25, delta=0.03)

    def test_fill_asks_the_scene_and_says_what_happened_with_one_undo_entry(self):
        self.open()
        self.click("colorfill")
        self.assertEqual(self.scene.paint_calls[-1], ("fill",))
        self.step()
        self.assertEqual(self.items()["color-hint"].label, "Filled 10 vertices with #D93636")
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("paint", 1))

    def test_a_refused_fill_costs_no_undo_entry(self):
        self.scene.fill_result = (False, "Everything is masked or hidden", 0)
        self.open()
        self.click("colorfill")
        self.step()
        self.assertEqual(self.items()["color-hint"].label, "Everything is masked or hidden")
        self.assertIsNone(self.session.undo_log.last())

    def test_show_colors_switches_the_viewport_colour_type_both_ways(self):
        self.open()
        self.click("colorshow")
        self.assertEqual(self.scene.look_calls[-1], ("color", "VERTEX"))
        self.scene.paint["show"] = True
        self.step()
        self.assertTrue(self.items()["colorshow"].on)
        self.click("colorshow")
        self.assertEqual(self.scene.look_calls[-1], ("color", "MATERIAL"))

    def test_the_note_goes_away_with_the_page(self):
        self.open()
        self.click("colorfill")
        self.click("ptab:Settings")
        self.click("ptab:Settings")
        self.step()
        self.assertTrue(self.items()["color-hint"].label.startswith("Pick from the model"))

    def test_the_page_fits_with_the_card(self):
        state = {"mode": "SCULPT", "page": "Brushes", "tabs": ("Brushes", "Mask"), "tool": "brush",
                 "radius": 0.05, "strength": 0.5, "stabilizer": 0.02, "mirror": (False, False, False),
                 "paint": {"color": RED, "show": True}, "color_note": "Picked #336699"}
        built = frame_layout.layout(state)
        self.assertIsNone(overlapping(built.items))
        self.assertTrue(all(-panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                            for i in built.items))


class PickColorTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.paint = {"color": RED, "show": False}
        self.session = Session(self.scene)
        self.session.prefs.assign("left:a", "pick_color")
        self.t = 0

    def press(self, right):
        left = fakes.hand_at((0.5, 0.0, 0.5))
        for a in (0.0, 1.0, 0.0):
            self.t += 1
            left.a = a
            self.session.step(fakes.frame(self.t, right=right, left=left))

    def test_the_action_is_in_the_list_and_free_by_default(self):
        from vrmodeler.core.shortcuts import ACTION_KEYS, DEFAULTS
        self.assertIn("pick_color", ACTION_KEYS)
        self.assertNotIn("pick_color", DEFAULTS.values())

    def test_the_button_picks_from_where_the_right_hand_points(self):
        right = fakes.hand_at((0.1, 0.05, 1.0), rot=LEVEL)
        self.press(right)
        call = next(c for c in self.scene.paint_calls if c[0] == "pick")
        self.assertLess(mathx.distance(call[1], (0.1, 0.05, 1.0)), 1e-9)
        self.assertLess(mathx.distance(call[2], (0.0, 0.0, -1.0)), 1e-9)
        self.assertEqual(self.session.tool_state.note, "Picked #336699")
        self.assertEqual(self.session.tool_state.color_note, "Picked #336699")
        self.assertEqual(self.session.tool_state.color_hsv, color_spec.to_hsv((0.2, 0.4, 0.6)))
        self.assertEqual(self.scene.paint["color"], (0.2, 0.4, 0.6))

    def test_a_miss_says_why_and_keeps_the_colour(self):
        self.scene.pick_result = (None, "Aim at the object to pick a color")
        self.press(fakes.hand_at((0.1, 0.05, 1.0), rot=LEVEL))
        self.assertEqual(self.session.tool_state.note, "Aim at the object to pick a color")
        self.assertEqual(self.scene.paint["color"], RED)
        self.assertIsNone(self.session.tool_state.color_hsv)

    def test_without_the_right_hand_nothing_is_asked(self):
        self.press(fakes.Hand())
        self.assertEqual([c for c in self.scene.paint_calls if c[0] == "pick"], [])


if __name__ == "__main__":
    unittest.main()
