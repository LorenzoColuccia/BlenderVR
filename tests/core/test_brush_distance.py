import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import brush_distance, shortcuts
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import ToolState


class DistanceNumbersTests(unittest.TestCase):
    def test_bad_values_fall_back_and_good_ones_are_clamped(self):
        for bad in (None, "x", True, float("nan"), float("inf"), [1]):
            self.assertEqual(brush_distance.clean(bad), brush_distance.DEFAULT)
        self.assertEqual(brush_distance.clean(9), brush_distance.MAX)
        self.assertEqual(brush_distance.clean(-1), brush_distance.MIN)
        self.assertEqual(brush_distance.clean(0.42), 0.42)

    def test_a_nudge_moves_by_a_step_and_stops_at_the_ends(self):
        self.assertAlmostEqual(brush_distance.nudge(0.3, 1), 0.35)
        self.assertAlmostEqual(brush_distance.nudge(0.3, -1), 0.25)
        self.assertAlmostEqual(brush_distance.nudge(0.42, 1), 0.45)
        value = brush_distance.DEFAULT
        for _ in range(30):
            value = brush_distance.nudge(value, 1)
        self.assertEqual(value, brush_distance.MAX)
        for _ in range(30):
            value = brush_distance.nudge(value, -1)
        self.assertEqual(value, brush_distance.MIN)

    def test_the_text_is_in_centimetres(self):
        self.assertEqual(brush_distance.text(0.3), "30 cm")
        self.assertEqual(brush_distance.text(0.55), "55 cm")

    def test_the_tool_state_starts_from_the_given_distance(self):
        self.assertEqual(ToolState().brush_distance, 0.3)
        self.assertEqual(ToolState(0.6).brush_distance, 0.6)


class DistancePreferenceTests(unittest.TestCase):
    def test_the_preferences_keep_the_distance_and_survive_garbage(self):
        saved = []
        prefs = shortcuts.Preferences({"brush_distance": 0.5}, saved.append)
        self.assertEqual(prefs.brush_distance, 0.5)
        prefs.save()
        self.assertEqual(saved[-1]["brush_distance"], 0.5)
        self.assertEqual(shortcuts.Preferences().brush_distance, brush_distance.DEFAULT)
        self.assertEqual(shortcuts.Preferences({"brush_distance": "far"}).brush_distance,
                         brush_distance.DEFAULT)

    def test_a_session_starts_with_the_stored_distance(self):
        scene = fakes.FakeScene()
        scene.load_preferences = lambda: {"brush_distance": 0.6}
        session = Session(scene)
        self.assertEqual(session.tool_state.brush_distance, 0.6)


class DistanceCardTests(UiSession):
    def settings(self):
        self.step()
        self.click("ptab:Settings")
        self.step()

    def test_the_card_shows_the_distance_with_two_nudge_buttons(self):
        self.settings()
        items = self.items()
        self.assertEqual(items["bd-value"].label, "30 cm")
        for key in ("bd:-1", "bd:1", "bd-label", "bd-hint"):
            self.assertIn(key, items)

    def test_a_nudge_changes_the_tools_and_the_saved_preference(self):
        self.settings()
        self.click("bd:1")
        self.assertAlmostEqual(self.session.prefs.brush_distance, 0.35)
        self.assertAlmostEqual(self.session.tool_state.brush_distance, 0.35)
        self.assertAlmostEqual(self.scene.preferences["brush_distance"], 0.35)
        self.assertEqual(self.items()["bd-value"].label, "35 cm")
        self.click("bd:-1")
        self.click("bd:-1")
        self.assertAlmostEqual(self.session.sculpt.tools.brush_distance, 0.25)
        self.assertEqual(self.scene.undo_steps, [])

    def test_the_brush_sphere_uses_the_new_distance_and_deform_reads_the_same_number(self):
        self.settings()
        for _ in range(4):
            self.click("bd:1")
        self.assertAlmostEqual(self.session.tool_state.brush_distance, 0.5)
        self.assertAlmostEqual(self.session.sculpt.distance(), 0.5)
        self.assertIs(self.session.deform.tools, self.session.tool_state)
        self.assertIs(self.session.sculpt.tools, self.session.tool_state)


if __name__ == "__main__":
    unittest.main()
