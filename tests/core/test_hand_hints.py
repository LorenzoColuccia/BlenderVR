import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import hand_hints, mathx, shortcuts
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import ToolState

HEAD = ((0.0, 0.0, 1.6), mathx.q_look((0.0, 1.0, 0.0)))
HAND = (0.05, 0.4, 1.45)
SIDEWAYS = mathx.q_look((-1.0, 0.0, 0.5))
AWAY = mathx.q_look((0.0, 1.0, 0.0))
STEP = 0.05


class DescribeTests(unittest.TestCase):
    def describe(self, action, mode="OBJECT", gizmo=False, pinned=False):
        tools = ToolState()
        tools.gizmo = gizmo
        return hand_hints.describe(action, mode, tools, pinned)

    def test_a_plain_action_shows_its_name_and_nothing_shows_a_dash(self):
        self.assertEqual(self.describe("undo"), "Undo")
        self.assertEqual(self.describe("none"), hand_hints.NOTHING)

    def test_the_gizmo_button_says_what_the_next_click_does_and_nothing_outside_object_mode(self):
        self.assertEqual(self.describe("gizmo"), "Show gizmo (local)")
        self.assertEqual(self.describe("gizmo", gizmo="local"), "Gizmo: global")
        self.assertEqual(self.describe("gizmo", gizmo="global"), "Hide gizmo")
        self.assertEqual(self.describe("gizmo", mode="SCULPT"), hand_hints.NOTHING)

    def test_the_panel_button_follows_the_pin(self):
        self.assertEqual(self.describe("panel"), "Menu (hold)")
        self.assertEqual(self.describe("panel", pinned=True), "Close menu")

    def test_the_sculpt_only_actions_do_nothing_elsewhere(self):
        for action in ("stabilizer", "lens", "mres_up", "mres_down"):
            self.assertEqual(self.describe(action, mode="SCULPT"), dict(shortcuts.ACTIONS)[action])
            self.assertEqual(self.describe(action, mode="OBJECT"), hand_hints.NOTHING)
            self.assertEqual(self.describe(action, mode="EDIT"), hand_hints.NOTHING)

    def test_every_action_has_a_description_in_every_mode(self):
        for action in shortcuts.ACTION_KEYS:
            for mode in ("OBJECT", "SCULPT", "EDIT"):
                self.assertTrue(self.describe(action, mode=mode))

    def test_the_rows_cover_the_six_buttons_in_hand_order_with_the_current_bindings(self):
        rows = hand_hints.lines(dict(shortcuts.DEFAULTS, **{"left:a": "mode_sculpt"}), "OBJECT", ToolState(), False)
        self.assertEqual([name for name, _ in rows],
                         ["Right A", "Right B", "Right stick", "Left X", "Left Y", "Left stick"])
        self.assertEqual([text for _, text in rows],
                         ["Undo", "Redo", "Show gizmo (local)", "Sculpt Mode", "Menu (hold)", "Reset view"])

    def test_the_pose_sits_above_the_hand_and_faces_the_head(self):
        origin, rot, scale = hand_hints.pose(HAND, HEAD, 2.0)
        self.assertGreater(origin[2], HAND[2])
        self.assertAlmostEqual(mathx.distance(origin, HAND), hand_hints.LIFT * 2.0, places=6)
        self.assertEqual(scale, 2.0)
        normal = mathx.q_rotate(rot, (0.0, 0.0, 1.0))
        self.assertGreater(mathx.dot(normal, mathx.normalize(mathx.sub(HEAD[0], origin))), 0.9)


class HintToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.selection = ["Blob"]
        self.session = Session(self.scene)
        self.t = 0.0

    def hand(self, loc=HAND, rot=SIDEWAYS):
        return fakes.hand_at(loc, rot=rot)

    def wait(self, seconds, right=None):
        for _ in range(round(seconds / STEP)):
            self.t += STEP
            self.session.step(Frame(t=self.t, head=HEAD, right=right or self.hand()))
        return self.session.view()["hints"]

    def test_looking_at_the_controller_brings_the_legend_up_after_a_moment(self):
        self.assertEqual(self.wait(0.1), [])
        found = self.wait(0.5)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["lines"][2], ("Right stick", "Show gizmo (local)"))

    def test_pointing_away_from_yourself_keeps_it_hidden(self):
        self.assertEqual(self.wait(1.0, right=self.hand(rot=AWAY)), [])

    def test_looking_elsewhere_keeps_it_hidden(self):
        self.assertEqual(self.wait(1.0, right=self.hand(loc=(2.0, 0.3, 0.3))), [])

    def test_losing_the_hand_hides_it_at_once(self):
        self.wait(0.6)
        self.assertEqual(self.wait(STEP, right=fakes.Hand()), [])

    def test_the_setting_turns_it_off_and_on(self):
        self.session.prefs.hints = False
        self.assertEqual(self.wait(1.0), [])
        self.session.prefs.hints = True
        self.assertEqual(len(self.wait(0.6)), 1)

    def test_the_text_follows_the_state_of_the_gizmo_and_the_mode(self):
        self.session.tool_state.gizmo = "local"
        self.assertEqual(self.wait(0.6)[0]["lines"][2][1], "Gizmo: global")
        self.scene.sculpt_object = "Blob"
        self.assertEqual(self.wait(STEP)[0]["lines"][2][1], hand_hints.NOTHING)

    def test_the_menu_button_reads_close_while_the_panel_is_pinned(self):
        self.assertEqual(self.wait(0.6)[0]["lines"][4], ("Left Y", "Menu (hold)"))
        self.session.menu.pinned = True
        self.assertEqual(self.wait(STEP)[0]["lines"][4], ("Left Y", "Close menu"))

    def test_it_is_on_by_default_and_the_choice_is_kept(self):
        self.assertTrue(shortcuts.Preferences(None).hints)
        self.assertFalse(shortcuts.Preferences({"hints": False}).hints)
        self.assertFalse(shortcuts.Preferences({"hints": False}).to_dict()["hints"])
        self.assertTrue(shortcuts.Preferences(shortcuts.Preferences(None).to_dict()).hints)

    def test_closing_the_session_clears_it(self):
        self.wait(0.6)
        self.session.hints.cancel()
        self.assertEqual(self.session.view()["hints"], [])


class SettingTests(UiSession):
    def test_the_display_card_toggle_turns_the_hints_off_and_saves_it(self):
        self.step()
        self.click("ptab:Settings")
        self.assertTrue(self.items()["showhints"].on)
        self.click("showhints")
        self.assertFalse(self.session.prefs.hints)
        self.assertFalse(self.scene.preferences["hints"])
        self.assertFalse(self.items()["showhints"].on)


if __name__ == "__main__":
    unittest.main()
