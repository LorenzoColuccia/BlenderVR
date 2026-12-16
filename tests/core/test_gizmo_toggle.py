import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import gizmo_tool, mathx, shortcuts
from vrmodeler.core.inputs import Hand


class KeyMigrationTests(unittest.TestCase):
    def test_the_old_default_of_the_right_stick_becomes_the_gizmo_once(self):
        old = {"shortcuts": {"right:stick_click": "home", "left:stick_click": "home"}}
        prefs = shortcuts.Preferences(old)
        self.assertEqual(prefs.shortcuts["right:stick_click"], "gizmo")
        self.assertEqual(prefs.shortcuts["left:stick_click"], "home")
        self.assertTrue(prefs.to_dict()["gizmo_key"])

    def test_a_later_choice_is_kept(self):
        prefs = shortcuts.Preferences({"gizmo_key": True, "shortcuts": {"right:stick_click": "home"}})
        self.assertEqual(prefs.shortcuts["right:stick_click"], "home")
        prefs = shortcuts.Preferences({"shortcuts": {"right:stick_click": "delete"}})
        self.assertEqual(prefs.shortcuts["right:stick_click"], "delete")

    def test_nothing_stored_gives_the_new_defaults_and_the_action_is_listed(self):
        prefs = shortcuts.Preferences(None)
        self.assertEqual(prefs.shortcuts["right:stick_click"], "gizmo")
        self.assertIn("gizmo", shortcuts.ACTION_KEYS)
        prefs.reset()
        self.assertEqual(prefs.shortcuts["right:stick_click"], "gizmo")


class ToggleTests(UiSession):
    def click_stick(self):
        self.t += 1
        hand = Hand(grip=(mathx.ORIGIN, mathx.IDENTITY_Q), stick_click=1.0, active=True)
        self.session.step(fakes.frame(self.t, right=hand))
        self.step(Hand(active=True))

    def test_the_right_stick_click_turns_the_gizmo_on_and_off(self):
        tools = self.session.tool_state
        self.click_stick()
        self.assertTrue(tools.gizmo)
        self.click_stick()
        self.assertFalse(tools.gizmo)

    def test_turning_it_on_lets_go_of_a_transform_mode_and_a_shape(self):
        tools = self.session.tool_state
        tools.xform, tools.place = "move", "cube"
        self.click_stick()
        self.assertEqual((tools.gizmo, tools.xform, tools.place), (True, None, None))

    def test_without_a_selection_it_says_to_select_one(self):
        self.scene.selection = []
        self.click_stick()
        self.assertEqual(self.session.tool_state.xform_note, "Select an object first")

    def test_outside_object_mode_it_does_nothing(self):
        self.scene.sculpt_object = "Blob"
        self.click_stick()
        self.assertFalse(self.session.tool_state.gizmo)
        self.assertFalse(gizmo_tool.toggle(self.scene, self.session.tool_state))

    def test_leaving_object_mode_switches_it_off(self):
        self.click_stick()
        self.session.tool_state.sync("SCULPT")
        self.assertFalse(self.session.tool_state.gizmo)

    def test_the_transform_card_has_a_toggle_that_mirrors_the_state(self):
        self.step()
        self.assertFalse(self.items()["gizmo"].on)
        self.click("gizmo")
        self.assertTrue(self.session.tool_state.gizmo)
        self.assertTrue(self.items()["gizmo"].on)
        self.click("xf:move")
        self.assertFalse(self.session.tool_state.gizmo)
        self.assertEqual(self.session.tool_state.xform, "move")

    def test_choosing_a_shape_switches_the_gizmo_off(self):
        self.click_stick()
        self.step()
        self.click("prim:cube")
        self.assertFalse(self.session.tool_state.gizmo)


if __name__ == "__main__":
    unittest.main()
