import unittest

import fakes
from test_interface import UiSession
from vrmodeler.core import shortcuts
from vrmodeler.core.calibrate import Calibration
from vrmodeler.core.inputs import Buttons, ButtonEvent, Frame


def squeeze_frames(values, start=0.0, step=0.1):
    for i, value in enumerate(values):
        yield Frame(t=start + i * step, left=fakes.hand_at((0, 0, 1), squeeze=value))


class CalibrationTests(unittest.TestCase):
    def test_resting_grip_offset_no_longer_sticks(self):
        calibration, buttons = Calibration(), Buttons()
        values = [0.41] * 40 + [1.0] * 3 + [0.41] * 5 + [1.0] * 3 + [0.41] * 3
        events = []
        for frame in squeeze_frames(values):
            events += buttons.update(calibration.apply(frame, buttons.is_down))
        self.assertEqual([(e.button, e.pressed) for e in events if e.hand == "left"],
                         [("squeeze", True), ("squeeze", False), ("squeeze", True),
                          ("squeeze", False)])
        self.assertGreater(calibration.base[("left", "squeeze")], 0.38)

    def test_raw_frame_is_untouched(self):
        frame = next(squeeze_frames([0.5]))
        Calibration().apply(frame, lambda side, name: False)
        self.assertEqual(frame.left.squeeze, 0.5)


class ShortcutTests(UiSession):
    def press(self, hand, button):
        events = self.session.shortcuts.update(None, [ButtonEvent(hand, button, True),
                                                      ButtonEvent(hand, button, False)])
        self.assertEqual(events, [])

    def test_defaults_and_assign_by_pressing(self):
        tool = self.session.shortcuts
        self.assertEqual(tool.resolve("right", "a"), "undo")
        self.assertIsNone(tool.resolve("left", "b"))
        self.session.prefs.assign("left:b", "none")
        left_b = [ButtonEvent("left", "b", True)]
        self.assertEqual(tool.update(None, left_b), [])
        self.assertEqual(tool.seen, 0)
        self.assertEqual(self.scene.edit_calls, [])
        self.assertTrue(self.session.menu.pinned)
        self.step()
        self.click("ptab:Settings")
        self.click("scset:*")
        self.click("scpick:delete")
        self.assertIsNone(tool.resolve("right", "a"))
        self.press("right", "stick_click")
        self.assertEqual(self.scene.preferences["shortcuts"]["right:stick_click"], "delete")
        self.step()
        self.assertEqual(self.items()["scset:right:stick_click"].label, "Delete")
        self.press("right", "stick_click")
        self.assertEqual(self.scene.edit_calls[-1], ("object", "delete"))
        self.assertEqual(self.scene.undo_steps, ["Delete"])

    def test_left_y_is_in_the_settings_list_and_can_take_any_action(self):
        self.step()
        self.click("ptab:Settings")
        self.assertEqual(self.items()["in:left:b"].label, "Left Y")
        self.assertEqual(self.items()["scset:left:b"].label, "Menu (hold)")
        self.click("scset:left:b")
        self.click("scpick:redo")
        self.assertEqual(self.scene.preferences["shortcuts"]["left:b"], "redo")
        self.step()
        self.assertEqual(self.items()["scset:left:b"].label, "Redo")
        self.click("scset:*")
        self.click("scpick:delete")
        self.press("left", "b")
        self.assertEqual(self.scene.preferences["shortcuts"]["left:b"], "delete")
        self.step()
        self.assertEqual(self.items()["scset:left:b"].label, "Delete")
        self.click("screset")
        self.assertEqual(self.session.prefs.shortcuts["left:b"], "panel")

    def test_saved_shortcuts_from_before_left_y_still_load(self):
        old = {"right:a": "redo", "left:a": "undo", "right:b": "undo",
               "right:stick_click": "home", "left:stick_click": "none"}
        prefs = shortcuts.Preferences({"shortcuts": old})
        self.assertEqual(prefs.shortcuts["left:b"], "panel")
        self.assertEqual(prefs.shortcuts["right:a"], "redo")

    def test_assign_from_list_outline_and_reset(self):
        self.step()
        self.click("ptab:Settings")
        self.click("scset:left:a")
        self.click("scpick:mode_sculpt")
        self.press("left", "a")
        self.assertEqual(self.scene.current_mode(), "SCULPT")
        self.press("left", "a")
        self.step()
        self.click("outline:off")
        self.assertEqual(self.session.view()["outline"], "off")
        self.assertEqual(self.scene.preferences["outline"], "off")
        self.click("showstatus")
        self.assertTrue(self.session.menu.show_status)
        self.assertTrue(self.scene.preferences["status"])
        self.click("screset")
        self.assertEqual(self.session.prefs.shortcuts, shortcuts.DEFAULTS)
        prefs = shortcuts.Preferences({"shortcuts": {"left:a": "bogus", "x:y": "undo"},
                                       "outline": "neon"})
        self.assertEqual(prefs.shortcuts, shortcuts.DEFAULTS)
        self.assertEqual(prefs.outline, "corners")

    def test_next_tool_and_delete_button(self):
        self.step()
        self.click("obj:delete")
        self.assertEqual(self.scene.edit_calls[-1], ("object", "delete"))
        self.scene.sculpt_object = "Blob"
        self.step()
        self.session.prefs.assign("left:a", "next_tool")
        self.press("left", "a")
        self.assertEqual(self.session.tool_state.tool, "line_project")
        self.press("left", "a")
        self.assertEqual(self.session.tool_state.tool, "line_trim")


if __name__ == "__main__":
    unittest.main()
