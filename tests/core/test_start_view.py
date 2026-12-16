import math
import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import navigation, shortcuts, start_view
from vrmodeler.core.session import Session


class StartValuesTests(unittest.TestCase):
    def test_the_defaults_put_the_origin_in_front_and_a_little_below_the_eyes(self):
        values = start_view.clean(None)
        self.assertEqual(start_view.target(values), (0.0, -0.8, 0.5))

    def test_bad_values_fall_back_and_good_ones_are_clamped(self):
        values = start_view.clean({"distance": 99, "height": "x"})
        self.assertEqual(values["distance"], start_view.LIMITS["distance"][1])
        self.assertEqual(values["height"], start_view.DEFAULTS["height"])
        for bad in (True, float("nan"), float("inf"), [], "1"):
            self.assertEqual(start_view.clean({"distance": bad})["distance"],
                             start_view.DEFAULTS["distance"])
        self.assertEqual(start_view.clean([1, 2]), start_view.DEFAULTS)

    def test_nudging_moves_one_step_and_stops_at_the_limits(self):
        values = start_view.clean(None)
        start_view.nudge(values, "distance", 1)
        self.assertAlmostEqual(values["distance"], 0.9)
        for _ in range(60):
            start_view.nudge(values, "distance", -1)
        self.assertEqual(values["distance"], start_view.LIMITS["distance"][0])
        start_view.nudge(values, "nothing", 1)
        self.assertEqual(sorted(values), sorted(start_view.NAMES))

    def test_the_text_is_in_centimetres(self):
        self.assertEqual(start_view.text(0.8), "80 cm")
        self.assertEqual(start_view.text(-0.5), "-50 cm")

    def test_the_preferences_keep_the_start_view(self):
        saved = []
        prefs = shortcuts.Preferences({"start_view": {"distance": 1.5}}, saved.append)
        self.assertEqual(prefs.start["distance"], 1.5)
        prefs.nudge_start("height", 1)
        self.assertAlmostEqual(saved[-1]["start_view"]["height"], 0.6)
        self.assertEqual(shortcuts.Preferences({"start_view": 3}).start, start_view.DEFAULTS)


class StartViewTests(unittest.TestCase):
    def make(self):
        self.nav = fakes.FakeNavigator()
        self.rig = fakes.Rig(self.nav)
        self.session = Session(fakes.FakeScene(), navigator=self.nav)

    def step(self, t, **hands):
        return self.session.step(self.rig.frame(t, **hands))

    def test_the_first_frame_sets_the_base_pose_once_and_not_the_navigation(self):
        self.make()
        self.step(0)
        self.step(1)
        self.step(2)
        self.assertEqual(self.nav.bases, [((0.0, -0.8, 0.5), 0.0)])
        self.assertEqual(self.nav.sim, navigation.IDENTITY)

    def test_the_saved_numbers_decide_the_base_pose(self):
        self.make()
        self.session.prefs.start["distance"] = 1.2
        self.session.prefs.start["height"] = -0.2
        self.step(0)
        self.assertEqual(self.nav.bases, [((0.0, -1.2, -0.2), 0.0)])

    def test_the_stick_click_goes_back_to_the_start_view_and_forgets_the_navigation(self):
        self.make()
        self.step(0)
        self.nav.sim = ((3.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 2.0)
        self.step(1, right=self.rig.hand((0.0, 0.0, 1.0), stick_click=1.0))
        self.assertEqual(self.nav.sim, navigation.IDENTITY)
        self.assertEqual(len(self.nav.bases), 2)

    def test_without_a_navigator_nothing_happens(self):
        session = Session(fakes.FakeScene())
        session.step(fakes.frame(0))
        self.assertIsNone(session.navigation.start)

    def test_the_base_angle_is_always_straight_ahead(self):
        self.make()
        self.step(0)
        self.assertTrue(math.isclose(self.nav.bases[0][1], 0.0))


class StartCardTests(UiSession):
    def settings(self):
        self.step()
        self.click("ptab:Settings")
        self.step()

    def test_the_card_has_two_nudge_rows_and_a_button(self):
        self.settings()
        items = self.items()
        self.assertEqual(items["val:distance"].label, "80 cm")
        self.assertEqual(items["val:height"].label, "50 cm")
        for key in ("sv:distance:-1", "sv:distance:1", "sv:height:-1", "sv:height:1", "svgo"):
            self.assertIn(key, items)

    def test_a_nudge_changes_the_number_and_returns_to_the_start_view(self):
        nav = fakes.FakeNavigator()
        self.session = Session(self.scene, navigator=nav)
        fakes.open_menu(self)
        self.settings()
        self.click("sv:distance:1")
        self.assertAlmostEqual(self.session.prefs.start["distance"], 0.9)
        self.assertEqual(nav.bases[-1], ((0.0, -0.9, 0.5), 0.0))
        self.assertEqual(self.items()["val:distance"].label, "90 cm")
        self.click("svgo")
        self.assertEqual(len(nav.bases), 3)


if __name__ == "__main__":
    unittest.main()
