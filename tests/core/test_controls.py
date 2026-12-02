import unittest

import fakes
from test_interface import UiSession
from test_menu import HEAD, WRIST, palm_toward
from vrmodeler.core import mathx, shortcuts, wrist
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


class WatchTests(unittest.TestCase):
    def test_back_of_hand_and_gaze_with_dwell(self):
        gesture = wrist.WatchGesture()
        hand = palm_toward(HEAD[0])
        self.assertFalse(gesture.update(hand, HEAD, 0.0))
        self.assertFalse(gesture.update(hand, HEAD, 0.1))
        self.assertTrue(gesture.update(hand, HEAD, 0.25))
        away = (HEAD[0], mathx.q_look((1.0, 0.0, 0.0)))
        self.assertTrue(gesture.update(hand, away, 0.3))
        self.assertFalse(gesture.update(hand, away, 0.6))
        palm = fakes.hand_at(WRIST, rot=mathx.q_between((1.0, 0.0, 0.0),
                                                       mathx.sub(HEAD[0], WRIST)))
        fresh = wrist.WatchGesture()
        self.assertFalse(fresh.update(palm, HEAD, 0.0) or fresh.update(palm, HEAD, 1.0))
        self.assertFalse(fresh.update(hand, HEAD, 2.0, blocked=True))

    def test_watch_pose_faces_the_head_above_the_wrist(self):
        hand = palm_toward(HEAD[0])
        origin, rot, scale = wrist.watch_pose(hand.grip, HEAD, 0.2, 1.0)
        normal = mathx.q_rotate(rot, (0.0, 0.0, 1.0))
        center = mathx.sub(origin, mathx.mul(mathx.q_rotate(rot, (0.0, 1.0, 0.0)), 0.1))
        anchor = mathx.add(WRIST, mathx.mul(mathx.q_rotate(hand.grip[1], wrist.BACK), 0.07))
        self.assertLess(mathx.distance(center, anchor), 1e-9)
        to_head = mathx.normalize(mathx.sub(HEAD[0], anchor))
        self.assertGreater(mathx.dot(normal, to_head), 0.999)


class ShortcutTests(UiSession):
    def press(self, hand, button):
        events = self.session.shortcuts.update(None, [ButtonEvent(hand, button, True),
                                                      ButtonEvent(hand, button, False)])
        self.assertEqual(events, [])

    def test_defaults_and_assign_by_pressing(self):
        tool = self.session.shortcuts
        self.assertEqual(tool.resolve("right", "a"), "undo")
        self.assertIsNone(tool.resolve("left", "b"))
        self.press("left", "b")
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

    def test_assign_from_list_outline_and_reset(self):
        self.step()
        self.click("ptab:Settings")
        self.click("scset:left:a")
        self.click("scpick:mode_edit")
        self.press("left", "a")
        self.assertEqual(self.scene.edit_object, "Blob")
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


if __name__ == "__main__":
    unittest.main()
