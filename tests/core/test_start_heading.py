import math
import unittest

import fakes

from vrmodeler.core import mathx, start_view
from vrmodeler.core.session import Session


class TurningNavigator(fakes.FakeNavigator):
    def __init__(self, tracked, lag=0.0, sign=1.0):
        super().__init__()
        self.tracked, self.lag, self.sign = tracked, lag, sign
        self.shown = 0.0
        self.pending = []

    def set_base(self, location, angle):
        super().set_base(location, angle)
        self.pending.append((self.clock + self.lag, angle))

    clock = 0.0

    def tick(self, now):
        self.clock = now
        while self.pending and self.pending[0][0] <= now:
            self.shown = self.pending.pop(0)[1]

    def head(self):
        yaw = self.tracked + self.sign * self.shown
        return ((0.0, -0.8, 0.5), mathx.q_look((math.cos(yaw), math.sin(yaw), -0.2)))


class HeadingTests(unittest.TestCase):
    def run_session(self, tracked, lag=0.0, seconds=3.0, sign=1.0, press=None):
        self.nav = TurningNavigator(tracked, lag, sign)
        session = Session(fakes.FakeScene(), navigator=self.nav)
        self.session = session
        t, results = 0.0, []
        while t <= seconds:
            self.nav.tick(t)
            frame = fakes.frame(t, right=press(t) if press else None)
            frame.head = self.nav.head()
            frame.nav = self.nav.sim
            session.step(frame)
            results.append(self.facing())
            t += 0.05
        return results

    def facing(self):
        forward = mathx.pose_forward(self.nav.head())
        return math.degrees(math.atan2(forward[1], forward[0]))

    def test_a_headset_that_starts_turned_ends_facing_the_world_origin(self):
        for tracked in (0.0, 1.0, -2.5, 3.0):
            self.run_session(tracked)
            self.assertAlmostEqual(self.facing(), 90.0, delta=2.5, msg=str(tracked))

    def test_a_headset_already_facing_it_is_left_alone(self):
        self.run_session(math.pi / 2.0)
        self.assertEqual({angle for _, angle in self.nav.bases}, {0.0})
        self.assertEqual(len(self.nav.bases), 1)

    def test_it_waits_for_the_pose_to_settle_before_correcting(self):
        self.run_session(0.7, seconds=0.2)
        self.assertEqual(len(self.nav.bases), 1)

    def test_a_slow_pose_does_not_make_it_overshoot(self):
        self.run_session(1.2, lag=0.15)
        self.assertAlmostEqual(self.facing(), 90.0, delta=2.5)

    def test_it_stops_after_a_few_tries(self):
        self.run_session(0.7, sign=0.0, seconds=6.0)
        self.assertLessEqual(len(self.nav.bases), 1 + start_view.TRIES)

    def test_a_correction_that_makes_it_worse_is_taken_back(self):
        self.run_session(0.7, sign=-1.0, seconds=3.0)
        self.assertEqual(self.nav.bases[-1][1], 0.0)
        self.assertLessEqual(len(self.nav.bases), 3)

    def test_looking_straight_down_gives_no_correction(self):
        self.nav = TurningNavigator(0.7)
        session = Session(fakes.FakeScene(), navigator=self.nav)
        for step in range(40):
            frame = fakes.frame(step * 0.1)
            frame.head = ((0.0, -0.8, 0.5), mathx.q_look((0.0, 0.0, -1.0)))
            session.step(frame)
        self.assertEqual(len(self.nav.bases), 1)

    def test_grabbing_the_world_stops_the_alignment(self):
        grab = lambda t: fakes.hand_at((0.0, 0.0, 1.0), squeeze=1.0) if t > 0.05 else None
        self.run_session(1.0, press=grab, seconds=2.0)
        self.assertEqual(len(self.nav.bases), 1)

    def test_going_home_turns_the_view_again(self):
        self.run_session(1.0)
        count = len(self.nav.bases)
        self.nav.tracked = -1.0
        self.session.navigation.go_home("right")
        self.assertEqual(len(self.nav.bases), count + 1)
        self.assertEqual(self.nav.bases[-1][1], 0.0)


if __name__ == "__main__":
    unittest.main()
