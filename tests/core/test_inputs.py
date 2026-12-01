import unittest

import fakes
from vrmodeler.core.inputs import ButtonEvent, Buttons, Frame


class ButtonTests(unittest.TestCase):
    def test_press_and_release_with_hysteresis(self):
        buttons = Buttons(press=0.6, release=0.35)
        steps = [0.5, 0.6, 0.4, 0.36, 0.35, 0.5, 0.7]
        seen = []
        for i, value in enumerate(steps):
            events = buttons.update(fakes.frame(i, right=fakes.hand_at((0, 0, 0), squeeze=value)))
            seen.append([e.pressed for e in events if e.button == "squeeze"])
        self.assertEqual(seen, [[], [True], [], [], [False], [], [True]])

    def test_inactive_hand_releases(self):
        buttons = Buttons()
        buttons.update(fakes.frame(0, right=fakes.hand_at((0, 0, 0), trigger=1.0)))
        hand = fakes.hand_at((0, 0, 0), trigger=1.0)
        hand.active = False
        events = buttons.update(fakes.frame(1, right=hand))
        self.assertEqual(events, [ButtonEvent("right", "trigger", False)])

    def test_release_all(self):
        buttons = Buttons()
        buttons.update(fakes.frame(0, left=fakes.hand_at((0, 0, 0), squeeze=1.0)))
        self.assertTrue(buttons.is_down("left", "squeeze"))
        events = buttons.release_all()
        self.assertEqual(events, [ButtonEvent("left", "squeeze", False)])
        self.assertFalse(buttons.is_down("left", "squeeze"))

    def test_bad_thresholds(self):
        with self.assertRaises(ValueError):
            Buttons(press=0.3, release=0.5)

    def test_frame_copy_is_independent(self):
        f = Frame()
        g = f.copy(t=2.0)
        g.right.squeeze = 1.0
        self.assertEqual(f.right.squeeze, 0.0)
        self.assertEqual(g.t, 2.0)
        with self.assertRaises(ValueError):
            f.hand("middle")


if __name__ == "__main__":
    unittest.main()
