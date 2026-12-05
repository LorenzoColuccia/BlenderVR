import unittest

from test_interface import UiSession

from vrmodeler.core import shortcuts, stabilizer


class StabilizerControlTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"

    def test_the_slider_sets_the_length_and_saves_it_when_released(self):
        self.step()
        self.assertEqual(self.items()["stabilize"].label, "Stabilizer off")
        self.assertEqual(self.session.sculpt.stabilize, 0.0)
        self.click("stabilize", 0.6)
        length = self.session.sculpt.stabilize
        self.assertAlmostEqual(length, stabilizer.unit_length(0.6), places=5)
        self.assertEqual(self.scene.preferences["stabilizer"], length)
        self.step()
        item = self.items()["stabilize"]
        self.assertEqual(item.label, stabilizer.label(length))
        self.assertAlmostEqual(item.value, 0.6, places=4)

    def test_the_far_left_of_the_slider_turns_it_off(self):
        self.session.sculpt.stabilize = 0.03
        self.step()
        self.click("stabilize", 0.01)
        self.assertEqual(self.session.sculpt.stabilize, 0.0)
        self.assertEqual(self.scene.preferences["stabilizer"], 0.0)

    def test_the_slider_is_for_the_brush_only(self):
        self.step()
        self.assertIn("stabilize", self.items())
        self.session.tool_state.choose("shape")
        self.step()
        self.assertNotIn("stabilize", self.items())
        self.session.tool_state.choose("line_trim")
        self.step()
        self.assertNotIn("stabilize", self.items())

    def test_the_shortcut_switches_between_off_and_the_last_length(self):
        self.step()
        shortcuts.execute(self.session, "stabilizer", "right")
        self.assertEqual(self.session.sculpt.stabilize, stabilizer.DEFAULT_LENGTH)
        self.assertEqual(self.scene.preferences["stabilizer"], stabilizer.DEFAULT_LENGTH)
        self.session.sculpt.stabilize = 0.05
        shortcuts.execute(self.session, "stabilizer", "right")
        self.assertEqual(self.session.sculpt.stabilize, 0.0)
        self.assertEqual(self.scene.preferences["stabilizer"], 0.0)
        shortcuts.execute(self.session, "stabilizer", "right")
        self.assertEqual(self.session.sculpt.stabilize, 0.05)

    def test_the_shortcut_does_nothing_outside_sculpt_mode(self):
        self.scene.sculpt_object = None
        shortcuts.execute(self.session, "stabilizer", "right")
        self.assertEqual(self.session.sculpt.stabilize, 0.0)
        self.assertNotIn("stabilizer", self.scene.preferences)

    def test_the_action_can_be_given_to_a_button(self):
        self.assertIn(("stabilizer", "Stabilizer"), shortcuts.ACTIONS)
        self.session.prefs.assign("left:a", "stabilizer")
        self.assertEqual(self.session.prefs.shortcuts["left:a"], "stabilizer")


if __name__ == "__main__":
    unittest.main()
