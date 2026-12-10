import unittest

import fakes
from test_menu import HEAD, palm_toward

from vrmodeler.core import mathx
from vrmodeler.core.inputs import ButtonEvent, Frame
from vrmodeler.core.session import Session

ELSEWHERE = (HEAD[0], mathx.q_look((1.0, 0.0, 0.0)))
STEP = 0.05


class LeftYAndPinning(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.sculpt_object = "Blob"
        self.session = Session(self.scene)
        self.t = 0.0
        self.left = palm_toward(HEAD[0])

    def step(self, head=ELSEWHERE, count=1):
        for _ in range(count):
            self.t += STEP
            self.session.step(Frame(t=self.t, head=head, left=self.left, right=fakes.Hand()))
        return self.session.view()["panel"]

    def tap(self):
        self.left.b = 1.0
        self.step()
        self.left.b = 0.0
        return self.step()

    def test_left_y_starts_as_pin_panel_so_the_panel_can_always_be_reached(self):
        self.assertEqual(self.session.prefs.shortcuts["left:b"], "panel")
        self.assertIsNotNone(self.tap())
        self.assertTrue(self.session.menu.pinned)
        self.assertEqual(self.session.shortcuts.seen, 0)
        self.assertIsNone(self.tap())
        self.assertFalse(self.session.menu.pinned)

    def test_left_y_set_to_nothing_does_nothing(self):
        self.session.prefs.assign("left:b", "none")
        self.assertIsNone(self.tap())
        self.assertEqual(self.session.shortcuts.seen, 0)
        self.assertFalse(self.session.menu.pinned)

    def test_left_y_can_be_undo_like_the_other_buttons(self):
        self.session.prefs.assign("left:b", "undo")
        self.tap()
        self.assertEqual(self.session.shortcuts.seen, 1)
        self.assertEqual(self.scene.preferences["shortcuts"]["left:b"], "undo")

    def test_pin_panel_keeps_it_up_wherever_you_look_and_a_second_press_lets_go(self):
        self.assertIsNotNone(self.tap())
        self.assertIsNotNone(self.step(count=40))
        self.assertIsNone(self.tap())

    def test_the_gaze_can_be_off_and_pin_panel_still_works(self):
        self.session.prefs.placement["gaze"] = 0.0
        self.assertIsNone(self.step(head=HEAD, count=40))
        self.assertIsNotNone(self.tap())

    def test_holding_left_y_shows_the_panel_only_while_pressed(self):
        self.left.b = 1.0
        self.step(count=12)
        self.assertIsNotNone(self.session.view()["panel"])
        self.left.b = 0.0
        self.assertIsNone(self.step())
        self.assertFalse(self.session.menu.pinned)

    def test_a_quick_tap_pins_and_a_long_hold_does_not(self):
        self.left.b = 1.0
        self.step(count=3)
        self.left.b = 0.0
        self.step()
        self.assertTrue(self.session.menu.pinned)
        self.assertIsNone(self.tap())
        self.left.b = 1.0
        self.step(count=12)
        self.left.b = 0.0
        self.step()
        self.assertFalse(self.session.menu.pinned)

    def test_the_hold_goes_through_the_event_path(self):
        self.session.shortcuts.update(None, [ButtonEvent("left", "b", True)])
        self.assertTrue(self.session.menu.holding.held)
        self.session.shortcuts.update(None, [ButtonEvent("left", "b", False)])
        self.assertFalse(self.session.menu.holding.held)

if __name__ == "__main__":
    unittest.main()
