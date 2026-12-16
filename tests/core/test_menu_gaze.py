import unittest

import fakes
from test_menu import HEAD, WRIST, palm_away, palm_toward, pointer_at

from vrmodeler.core import gaze, mathx, placement
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session

ELSEWHERE = (HEAD[0], mathx.q_look((1.0, 0.0, 0.0)))
STEP = 0.05


class LookAtTheWrist(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 1.0
        self.scene.touch_anywhere = True
        self.session = Session(self.scene)
        self.session.prefs.placement["gaze"] = 30.0
        self.t = 0.0
        self.left = palm_toward(HEAD[0])

    def step(self, head=HEAD, right=None, left=None):
        self.t += STEP
        frame = Frame(t=self.t, head=head, left=left or self.left, right=right or fakes.Hand())
        return self.session.step(frame)

    def wait(self, seconds, head=HEAD, left=None):
        for _ in range(round(seconds / STEP)):
            self.step(head, left=left)
        return self.session.view()["panel"]

    def shown(self):
        return self.session.view()["panel"] is not None

    def open_by_looking(self):
        self.wait(0.6)
        self.assertTrue(self.shown())

    def slider_point(self):
        data = self.session.view()["panel"]
        slider = next(i for i in data["items"] if i.key == "radius")
        origin, rot, scale = data["pose"]
        local = (slider.rect[0] + 1e-4, (slider.rect[1] + slider.rect[3]) / 2.0)
        return mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))

    def test_the_panel_comes_up_after_a_moment_of_looking_and_not_before(self):
        self.assertIsNone(self.wait(gaze.SHOW_DELAY - 0.1))
        self.assertIsNotNone(self.wait(0.3))
        self.assertFalse(self.session.menu.pinned)

    def test_it_is_anchored_to_the_left_hand_like_before(self):
        self.open_by_looking()
        pose = self.session.view()["panel"]["pose"]
        wanted = placement.mount(self.left.grip, placement.DEFAULTS, 1.0)
        self.assertLess(mathx.distance(pose[0], wanted[0]), 1e-9)
        self.assertAlmostEqual(pose[2], wanted[2])
        moved = fakes.hand_at((0.05, 0.02, 1.15), rot=self.left.grip[1])
        self.wait(0.1, left=moved)
        pose = self.session.view()["panel"]["pose"]
        wanted = placement.mount(moved.grip, placement.DEFAULTS, 1.0)
        self.assertLess(mathx.distance(pose[0], wanted[0]), 1e-9)

    def test_it_stays_while_you_look_and_goes_when_you_look_elsewhere(self):
        self.open_by_looking()
        self.assertIsNotNone(self.wait(2.0))
        self.assertIsNotNone(self.wait(gaze.HIDE_DELAY - 0.15, head=ELSEWHERE))
        self.assertIsNone(self.wait(0.5, head=ELSEWHERE))
        self.assertIsNotNone(self.wait(0.6))

    def test_a_quick_look_away_does_not_make_it_flicker(self):
        self.open_by_looking()
        self.wait(0.2, head=ELSEWHERE)
        self.assertIsNotNone(self.wait(0.2))

    def test_with_the_back_of_the_hand_to_you_it_does_not_come_up(self):
        self.assertIsNone(self.wait(1.5, left=palm_away()))

    def test_once_open_turning_the_wrist_away_shows_the_back_and_keeps_it(self):
        self.open_by_looking()
        data = self.wait(0.5, left=palm_away())
        self.assertIsNotNone(data)
        self.assertTrue(data["back"])

    def test_squeezing_the_left_grip_does_not_bring_it_up(self):
        grabbing = palm_toward(HEAD[0])
        grabbing.squeeze = 1.0
        self.assertIsNone(self.wait(1.5, left=grabbing))
        self.assertIsNotNone(self.wait(0.5))

    def test_a_zero_gaze_angle_turns_the_look_off(self):
        self.session.prefs.placement["gaze"] = 0.0
        self.assertIsNone(self.wait(1.5))

    def test_a_narrower_angle_needs_you_to_look_closer(self):
        slightly = (HEAD[0], mathx.q_look(mathx.normalize(mathx.sub((0.2, 0.0, 1.2), HEAD[0]))))
        self.assertIsNotNone(self.wait(0.6, head=slightly))
        self.wait(1.0, head=ELSEWHERE)
        self.session.prefs.placement["gaze"] = 5.0
        self.assertIsNone(self.wait(1.0, head=slightly))

    def test_losing_the_left_hand_hides_it_at_once(self):
        self.open_by_looking()
        gone = fakes.Hand()
        self.assertIsNone(self.wait(STEP, left=gone))

    def test_pointing_at_the_hand_with_the_trigger_no_longer_toggles_anything(self):
        self.step(right=pointer_at(WRIST))
        self.assertNotIn("ball", self.session.view())
        self.step(right=pointer_at(WRIST, trigger=1.0))
        self.assertFalse(self.session.menu.pinned)
        self.assertEqual(len(self.scene.dabs), 1)

    def test_x_hides_it_until_you_look_away_and_back(self):
        self.open_by_looking()
        data = self.session.view()["panel"]
        close = next(i for i in data["items"] if i.key == "close")
        origin, rot, scale = data["pose"]
        local = ((close.rect[0] + close.rect[2]) / 2.0, (close.rect[1] + close.rect[3]) / 2.0)
        target = mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))
        self.step(right=pointer_at(target))
        self.step(right=pointer_at(target, trigger=1.0))
        self.step(right=pointer_at(target))
        self.assertIsNone(self.wait(1.0))
        self.wait(1.0, head=ELSEWHERE)
        self.assertIsNotNone(self.wait(0.6))

    def test_a_slider_you_are_dragging_does_not_vanish_when_you_look_up(self):
        self.open_by_looking()
        target = self.slider_point()
        self.step(right=pointer_at(target, trigger=1.0))
        self.assertIsNotNone(self.session.menu.drag)
        for _ in range(round(2.0 / STEP)):
            self.step(head=ELSEWHERE, right=pointer_at(target, trigger=1.0))
        self.assertIsNotNone(self.session.view()["panel"])
        self.step(head=ELSEWHERE, right=pointer_at(target))
        self.assertIsNone(self.session.menu.drag)
        self.assertIsNone(self.wait(1.0, head=ELSEWHERE))

    def test_the_status_label_shows_while_the_panel_is_down(self):
        self.session.menu.show_status = True
        self.scene.sculpt_object = "Blob"
        self.step(head=ELSEWHERE)
        self.assertIsNotNone(self.session.view()["badge"])
        self.open_by_looking()
        self.assertIsNone(self.session.view()["badge"])


if __name__ == "__main__":
    unittest.main()
