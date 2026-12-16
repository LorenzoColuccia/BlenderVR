import unittest

import fakes

from vrmodeler.core import mathx, overlay
from vrmodeler.core.quickmode import HOLD_ACTIONS, INVERT, SMOOTH
from vrmodeler.core.session import Session
from vrmodeler.core.shortcuts import ACTION_KEYS

DOWN = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def pen(trigger=0.0):
    return fakes.hand_at((0.0, 0.0, 1.0), rot=DOWN, trigger=trigger)


class QuickModeTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.session = Session(self.scene)
        self.session.prefs.assign("left:a", SMOOTH)
        self.session.prefs.assign("left:b", INVERT)
        self.t = 0
        self.left = fakes.hand_at((0.5, 0.0, 0.5))

    def step(self, trigger=0.0, a=0.0, b=0.0):
        self.t += 1
        self.left.a, self.left.b = a, b
        return self.session.step(fakes.frame(self.t, right=pen(trigger), left=self.left))

    def brush_calls(self):
        return [call for call in self.scene.panel_calls if call[0] == "brush"]

    def test_both_are_in_the_list_of_actions(self):
        self.assertEqual(HOLD_ACTIONS, (SMOOTH, INVERT))
        for action in HOLD_ACTIONS:
            self.assertIn(action, ACTION_KEYS)

    def test_smooth_is_active_only_while_the_button_is_down(self):
        self.step()
        self.step(a=1.0)
        self.assertEqual(self.scene.brush["name"], "Smooth")
        self.step(a=1.0)
        self.step()
        self.assertEqual(self.scene.brush["name"], "Draw")
        self.assertEqual(self.brush_calls(), [("brush", "Smooth"), ("brush", "Draw")])

    def test_a_stroke_started_while_smooth_is_held_uses_the_smooth_brush(self):
        self.step(a=1.0)
        self.step(trigger=0.8, a=1.0)
        self.assertEqual(self.scene.brush["name"], "Smooth")
        self.step(a=1.0)
        self.assertEqual(self.scene.brush["name"], "Smooth")
        self.step()
        self.assertEqual(self.scene.brush["name"], "Draw")

    def test_the_brush_never_changes_in_the_middle_of_a_stroke(self):
        self.step(trigger=0.8)
        self.step(trigger=0.8, a=1.0)
        self.step(trigger=0.8, a=1.0)
        self.assertEqual(self.brush_calls(), [])
        self.step(a=1.0)
        self.step(a=1.0)
        self.assertEqual(self.scene.brush["name"], "Smooth")
        self.step(trigger=0.8, a=1.0)
        self.step(trigger=0.8)
        self.assertEqual(self.scene.brush["name"], "Smooth")
        self.step()
        self.step()
        self.assertEqual(self.scene.brush["name"], "Draw")

    def test_smooth_already_selected_is_left_alone(self):
        self.scene.brush["name"] = "Smooth"
        self.step(a=1.0)
        self.step()
        self.assertEqual(self.brush_calls(), [])
        self.assertEqual(self.scene.brush["name"], "Smooth")

    def test_a_brush_chosen_in_the_panel_during_the_hold_is_kept(self):
        self.step(a=1.0)
        self.scene.brush["name"] = "Clay"
        self.step()
        self.assertEqual(self.scene.brush["name"], "Clay")

    def test_outside_sculpt_mode_nothing_is_switched(self):
        self.scene.sculpt_object = None
        self.step(a=1.0)
        self.step()
        self.assertEqual(self.brush_calls(), [])
        self.assertEqual(self.session.errors, 0)

    def test_closing_the_session_puts_the_brush_back(self):
        self.step(a=1.0)
        self.assertEqual(self.scene.brush["name"], "Smooth")
        self.session.close()
        self.assertEqual(self.scene.brush["name"], "Draw")

    def test_invert_changes_the_mode_of_every_dab_while_held(self):
        self.step(trigger=0.8)
        self.step()
        self.step(trigger=0.8, b=1.0)
        self.step(b=1.0)
        self.step(trigger=0.8)
        self.step()
        self.assertEqual(self.scene.dab_modes, ["NORMAL", "INVERT", "NORMAL"])
        self.assertEqual(self.brush_calls(), [])

    def test_invert_tints_the_ring(self):
        self.step()
        plain = overlay.brush_rings(self.session.view())[0]["color"]
        self.step(b=1.0)
        tinted = overlay.brush_rings(self.session.view())[0]["color"]
        self.assertNotEqual(plain, tinted)
        self.step()
        self.assertEqual(overlay.brush_rings(self.session.view())[0]["color"], plain)

    def test_assigning_by_pressing_does_not_leave_the_button_held(self):
        self.session.prefs.assign("left:a", "none")
        self.session.shortcuts.capture = SMOOTH
        self.step(a=1.0)
        self.assertEqual(self.session.prefs.shortcuts["left:a"], SMOOTH)
        self.assertEqual(self.session.quick.held, {})
        self.step()
        self.assertEqual(self.brush_calls(), [])

    def test_the_hold_survives_in_the_saved_preferences(self):
        self.assertEqual(self.scene.preferences["shortcuts"]["left:a"], SMOOTH)
        again = Session(self.scene)
        self.assertEqual(again.prefs.shortcuts["left:a"], SMOOTH)


if __name__ == "__main__":
    unittest.main()
