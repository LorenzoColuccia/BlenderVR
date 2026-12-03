import unittest

from test_interface import UiSession, overlapping

from vrmodeler.core import frame_layout, lens, lens_actions, shortcuts
from vrmodeler.core.shortcuts import Preferences


class LensPreferences(unittest.TestCase):
    def test_the_size_is_kept_in_the_preferences(self):
        saved = []
        prefs = Preferences({"lens": "medium"}, saved.append)
        self.assertEqual(prefs.lens, "medium")
        prefs.lens = "large"
        prefs.save()
        self.assertEqual(saved[-1]["lens"], "large")
        self.assertEqual(Preferences(saved[-1]).lens, "large")

    def test_garbage_in_the_file_means_off(self):
        for bad in (None, "huge", 2, {}):
            self.assertEqual(Preferences({"lens": bad}).lens, "off", bad)
        self.assertEqual(Preferences().lens, "off")
        self.assertEqual(Preferences({"lens": "small"}).to_dict()["lens"], "small")


class LensControls(UiSession):
    def setUp(self):
        super().setUp()
        self.step()
        self.click("ptab:Look")

    def test_the_look_page_has_a_row_with_the_four_sizes(self):
        items = self.items()
        self.assertEqual([items[f"lens:{key}"].label for key in lens.SIZE_KEYS],
                         ["Off", "Small", "Medium", "Large"])
        self.assertEqual(items["title:Lens"].kind, "title")
        self.assertTrue(items["lens:off"].on)
        self.assertFalse(items["lens:medium"].on)

    def test_a_click_chooses_the_size_and_saves_it(self):
        self.click("lens:medium")
        self.assertEqual(self.scene.preferences["lens"], "medium")
        self.step()
        items = self.items()
        self.assertTrue(items["lens:medium"].on)
        self.assertFalse(items["lens:off"].on)
        self.assertEqual(self.session.view()["lens"], "medium")
        self.click("lens:off")
        self.assertEqual(self.scene.preferences["lens"], "off")

    def test_the_choice_is_written_in_the_recording_notes(self):
        notes = []
        self.session.menu.note = lambda kind, data: notes.append((kind, data))
        self.click("lens:large")
        self.assertEqual([n for n in notes if n[0] == "lens"], [("lens", {"size": "large"})])

    def test_an_unknown_size_is_ignored(self):
        item = self.items()["lens:off"]
        lens_actions.on_lens(self.session.menu, "gigantic", item)
        self.assertNotIn("lens", self.scene.preferences)

    def test_the_row_is_there_even_when_the_look_is_not_available(self):
        self.scene.look_state = lambda: None
        self.step()
        items = self.items()
        self.assertIn("hint", items)
        self.assertIn("lens:small", items)

    def test_the_page_fits_without_overlaps(self):
        state = {"mode": "SCULPT", "can_edit": True, "page": "Look", "tabs": ("Sculpt",),
                 "lens": "small", "look": None}
        built = frame_layout.layout(state)
        self.assertIsNone(overlapping(built.items))
        self.assertIn("lens:large", [item.key for item in built.items])


class LensShortcut(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.step()

    def test_the_shortcut_walks_through_the_sizes_and_saves_each_one(self):
        seen = []
        for _ in range(5):
            shortcuts.execute(self.session, "lens", "right")
            seen.append(self.session.prefs.lens)
            self.assertEqual(self.scene.preferences["lens"], self.session.prefs.lens)
        self.assertEqual(seen, ["small", "medium", "large", "off", "small"])

    def test_the_shortcut_does_nothing_outside_sculpt_mode(self):
        self.scene.sculpt_object = None
        shortcuts.execute(self.session, "lens", "right")
        self.assertEqual(self.session.prefs.lens, "off")
        self.assertNotIn("lens", self.scene.preferences)

    def test_the_action_can_be_given_to_a_button(self):
        self.assertIn(("lens", "Topology lens"), shortcuts.ACTIONS)
        self.session.prefs.assign("left:a", "lens")
        self.assertEqual(self.session.prefs.shortcuts["left:a"], "lens")


if __name__ == "__main__":
    unittest.main()
