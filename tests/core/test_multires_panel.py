import unittest

import fakes
from test_interface import UiSession, overlapping

from vrmodeler.core import frame_layout, multires_spec, panel
from vrmodeler.core.session import Session

LEVELS = {"total": 3, "sculpt": 2, "view": 3, "faces": 8192, "next_faces": 32768}
NONE_YET = {"total": 0, "sculpt": 0, "view": 0, "faces": 1280, "next_faces": 1280}


class SpecTests(unittest.TestCase):
    def test_counts_are_short(self):
        self.assertEqual([multires_spec.count_text(n) for n in (7, 999, 1000, 8192, 999_949, 999_999, 2_400_000)],
                         ["7", "999", "1.0k", "8.2k", "999.9k", "1.0M", "2.4M"])

    def test_the_summary_names_levels_and_faces(self):
        self.assertEqual(multires_spec.summary(LEVELS), "3 levels: 8.2k faces at Sculpt")
        self.assertEqual(multires_spec.summary(dict(LEVELS, total=1)), "1 level: 8.2k faces at Sculpt")
        self.assertEqual(multires_spec.summary(NONE_YET), "No levels yet: 1.3k faces")


class MultiresPanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.scene.multires = dict(LEVELS)

    def open(self):
        self.step()
        self.step()

    def test_no_card_without_a_sculpt_object(self):
        self.scene.multires = None
        self.open()
        self.assertNotIn("mres:subdivide", self.items())

    def test_the_card_shows_both_levels_and_the_two_subdivide_buttons(self):
        self.open()
        items = self.items()
        self.assertEqual(items["mres-sculpt"].label, "Sculpt 2/3")
        self.assertEqual(items["mres-view"].label, "View 3/3")
        self.assertEqual(items["mres-info"].label, "3 levels: 8.2k faces at Sculpt")
        self.assertEqual(items["mres:subdivide"].label, "Subdivide")
        self.assertEqual(items["mres:keep"].label, "Keep shape")

    def test_a_step_that_cannot_happen_is_greyed_out(self):
        self.scene.multires.update(sculpt=0, view=3)
        self.open()
        items = self.items()
        self.assertFalse(items["mres:sculpt-"].enabled)
        self.assertTrue(items["mres:sculpt+"].enabled)
        self.assertTrue(items["mres:view-"].enabled)
        self.assertFalse(items["mres:view+"].enabled)

    def test_without_levels_there_are_no_steppers_and_the_hint_says_so(self):
        self.scene.multires = dict(NONE_YET)
        self.open()
        items = self.items()
        self.assertNotIn("mres:sculpt+", items)
        self.assertNotIn("mres-view", items)
        self.assertEqual(items["mres-info"].label, "No levels yet: 1.3k faces")

    def test_the_buttons_step_the_right_level_and_leave_one_undo_entry_each(self):
        self.open()
        self.click("mres:sculpt-")
        self.click("mres:view-")
        self.assertEqual(self.scene.multires_calls, [("step", "sculpt", -1), ("step", "view", -1)])
        self.assertEqual((self.scene.multires["sculpt"], self.scene.multires["view"]), (1, 2))
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("multires", 1))
        self.step()
        self.assertEqual(self.items()["mres-sculpt"].label, "Sculpt 1/3")

    def test_subdividing_calls_the_scene_with_the_kind_and_the_card_follows(self):
        self.open()
        self.click("mres:keep")
        self.assertEqual(self.scene.multires_calls, [("subdivide", "keep")])
        self.step()
        items = self.items()
        self.assertEqual(items["mres-sculpt"].label, "Sculpt 4/4")
        self.assertEqual(self.session.undo_log.last().steps, 1)

    def test_a_refusal_shows_its_reason_and_costs_no_undo_entry(self):
        self.scene.subdivide_result = (False, "Too many faces: about 2.1M", 0)
        self.open()
        self.click("mres:subdivide")
        self.step()
        self.assertEqual(self.items()["mres-info"].label, "Too many faces: about 2.1M")
        self.assertIsNone(self.session.undo_log.last())
        self.scene.subdivide_result = None
        self.click("mres:subdivide")
        self.step()
        self.assertEqual(self.items()["mres-info"].label, "4 levels: 32.8k faces at Sculpt")

    def test_the_reason_goes_away_with_the_page(self):
        self.scene.subdivide_result = (False, "Blender could not subdivide this mesh", 0)
        self.open()
        self.click("mres:subdivide")
        self.click("ptab:Settings")
        self.click("ptab:Settings")
        self.step()
        self.assertTrue(self.items()["mres-info"].label.startswith("3 levels"))

    def test_the_page_fits_with_both_new_cards(self):
        state = {"mode": "SCULPT", "page": "Brushes", "tabs": ("Brushes", "Mask"), "tool": "brush",
                 "radius": 0.05, "strength": 0.5, "stabilizer": 0.02, "mirror": (False, False, False),
                 "voxel": 0.01, "voxel_faces": 2000.0, "multires": LEVELS,
                 "paint": {"color": (0.8, 0.2, 0.2), "show": False}}
        built = frame_layout.layout(state)
        self.assertIsNone(overlapping(built.items))
        self.assertTrue(all(-panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                            for i in built.items))


class MultiresShortcutTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.scene.multires = dict(LEVELS)
        self.session = Session(self.scene)
        self.session.prefs.assign("left:a", "mres_down")
        self.session.prefs.assign("left:b", "mres_up")
        self.t = 0

    def press(self, button):
        for value in (0.0, 1.0, 0.0):
            self.t += 1
            left = fakes.hand_at((0.5, 0.0, 0.5))
            setattr(left, button, value)
            self.session.step(fakes.frame(self.t, left=left))

    def test_the_two_actions_are_in_the_list_and_free_by_default(self):
        from vrmodeler.core.shortcuts import ACTION_KEYS, DEFAULTS
        for action in ("mres_up", "mres_down"):
            self.assertIn(action, ACTION_KEYS)
            self.assertNotIn(action, DEFAULTS.values())

    def test_down_and_up_move_the_sculpt_level_and_say_where_it_is(self):
        self.press("a")
        self.assertEqual(self.scene.multires_calls[-1], ("step", "sculpt", -1))
        self.assertEqual(self.session.tool_state.note, "Sculpt level 1/3")
        self.press("b")
        self.press("b")
        self.assertEqual(self.scene.multires["sculpt"], 3)
        self.assertEqual(self.session.undo_log.last().kind, "multires")

    def test_at_the_limit_the_note_says_so_and_nothing_is_logged(self):
        self.press("b")
        self.press("b")
        self.assertEqual(self.session.tool_state.note, "Sculpt level is already the limit")
        self.assertEqual(self.scene.multires["sculpt"], 3)

    def test_outside_sculpt_mode_nothing_happens(self):
        self.scene.sculpt_object = None
        self.press("a")
        self.assertEqual(self.scene.multires_calls, [])


if __name__ == "__main__":
    unittest.main()
