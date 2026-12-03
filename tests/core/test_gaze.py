import math
import unittest

from vrmodeler.core import gaze, mathx

HEAD = ((0.0, 0.0, 1.6), mathx.q_look((0.0, 1.0, 0.0)))


def toward(degrees):
    radians = math.radians(degrees)
    return (math.sin(radians), math.cos(radians), 1.6)


class Angle(unittest.TestCase):
    def test_zero_straight_ahead_and_growing_to_the_side_and_behind(self):
        self.assertAlmostEqual(gaze.angle(HEAD, (0.0, 2.0, 1.6)), 0.0)
        self.assertAlmostEqual(gaze.angle(HEAD, (1.0, 1.0, 1.6)), 45.0)
        self.assertAlmostEqual(gaze.angle(HEAD, (1.0, 0.0, 1.6)), 90.0)
        self.assertAlmostEqual(gaze.angle(HEAD, (0.0, -1.0, 1.6)), 180.0)

    def test_a_point_on_the_head_does_not_blow_up(self):
        self.assertTrue(math.isfinite(gaze.angle(HEAD, HEAD[0])))

    def test_height_counts_like_direction(self):
        self.assertAlmostEqual(gaze.angle(HEAD, (0.0, 1.0, 2.6)), 45.0)


class Visibility(unittest.TestCase):
    def setUp(self):
        self.gaze = gaze.WristGaze()

    def run_for(self, start, seconds, view, limit=30.0, front=True, blocked=False, holding=False):
        out, t = [], start
        while t <= start + seconds + 1e-9:
            out.append(self.gaze.update(t, view, limit, front, blocked, holding))
            t += 0.05
        return out

    def test_opens_only_after_the_look_has_lasted(self):
        shown = self.run_for(0.0, 0.2, 10.0)
        self.assertFalse(any(shown))
        self.assertTrue(self.run_for(0.25, 0.1, 10.0)[-1])
        self.assertTrue(self.gaze.open)

    def test_a_glance_shorter_than_the_delay_is_forgotten(self):
        self.run_for(0.0, 0.2, 10.0)
        self.run_for(0.25, 0.1, 80.0)
        self.assertFalse(any(self.run_for(0.4, 0.2, 10.0)))

    def test_stays_closed_outside_the_angle(self):
        self.assertFalse(any(self.run_for(0.0, 2.0, 35.0)))

    def test_stays_closed_when_the_panel_would_show_its_back(self):
        self.assertFalse(any(self.run_for(0.0, 2.0, 5.0, front=False)))

    def test_stays_closed_while_the_grip_is_squeezed(self):
        self.assertFalse(any(self.run_for(0.0, 2.0, 5.0, blocked=True)))

    def test_a_zero_angle_turns_the_look_off(self):
        self.assertFalse(any(self.run_for(0.0, 2.0, 0.0, limit=0.0)))

    def test_open_panel_survives_a_wider_angle_than_the_one_that_opened_it(self):
        self.run_for(0.0, 0.4, 10.0)
        self.assertTrue(all(self.run_for(1.0, 2.0, 30.0 + gaze.HOLD_EXTRA - 1.0)))
        self.assertTrue(all(self.run_for(3.1, 0.3, 30.0 + gaze.HOLD_EXTRA - 1.0, front=False)))

    def test_open_panel_closes_after_the_look_has_been_away_for_a_while(self):
        self.run_for(0.0, 0.4, 10.0)
        away = self.run_for(1.0, 1.0, 90.0)
        self.assertTrue(away[0])
        self.assertTrue(away[int(gaze.HIDE_DELAY / 0.05) - 1])
        self.assertFalse(away[-1])
        self.assertFalse(self.gaze.open)

    def test_a_short_look_away_does_not_close_it(self):
        self.run_for(0.0, 0.4, 10.0)
        self.run_for(1.0, 0.3, 90.0)
        self.assertTrue(all(self.run_for(1.4, 2.0, 10.0)))

    def test_holding_keeps_it_open_however_far_you_look(self):
        self.run_for(0.0, 0.4, 10.0)
        self.assertTrue(all(self.run_for(1.0, 3.0, 120.0, holding=True)))
        self.assertFalse(self.run_for(4.1, 1.0, 120.0)[-1])

    def test_squeezing_the_grip_does_not_close_an_open_panel(self):
        self.run_for(0.0, 0.4, 10.0)
        self.assertTrue(all(self.run_for(1.0, 1.0, 10.0, blocked=True)))

    def test_losing_the_hand_closes_at_once_and_starts_over(self):
        self.run_for(0.0, 0.4, 10.0)
        self.assertFalse(self.gaze.update(1.0, None, 30.0, True, False, False))
        self.assertFalse(self.gaze.open)
        self.assertFalse(self.gaze.update(1.05, 10.0, 30.0, True, False, False))

    def test_dismissed_stays_closed_until_you_look_away_and_back(self):
        self.run_for(0.0, 0.4, 10.0)
        self.gaze.dismiss()
        self.assertFalse(any(self.run_for(1.0, 1.0, 10.0)))
        self.assertFalse(any(self.run_for(2.1, 1.0, 30.0 + gaze.HOLD_EXTRA - 1.0)))
        self.assertFalse(any(self.run_for(3.2, 0.5, 90.0)))
        self.assertTrue(self.run_for(3.8, 0.4, 10.0)[-1])

    def test_dismissed_is_forgotten_when_the_hand_is_lost(self):
        self.gaze.dismiss()
        self.gaze.update(0.0, None, 30.0, True, False, False)
        self.assertTrue(self.run_for(0.1, 0.4, 10.0)[-1])


if __name__ == "__main__":
    unittest.main()
