import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import file_actions, savenames
from vrmodeler.core.session import Session
from vrmodeler.core.shortcuts import ACTION_KEYS


def present(existing):
    return lambda path: path.replace("\\", "/") in existing


class SaveNamesTests(unittest.TestCase):
    def test_a_version_number_is_split_from_the_name(self):
        self.assertEqual(savenames.split_version("model_007"), ("model", 7))
        self.assertEqual(savenames.split_version("model"), ("model", 0))
        self.assertEqual(savenames.split_version("model_7"), ("model_7", 0))
        self.assertEqual(savenames.split_version("my_model_012"), ("my_model", 12))

    def test_the_next_version_counts_on_from_the_current_one(self):
        self.assertEqual(savenames.next_version("/d/model.blend", present(set())).replace("\\", "/"),
                         "/d/model_001.blend")
        self.assertEqual(savenames.next_version("/d/model_007.blend", present(set())).replace("\\", "/"),
                         "/d/model_008.blend")

    def test_the_next_version_never_lands_on_a_file_that_exists(self):
        taken = {"/d/model_001.blend", "/d/model_002.blend", "/d/model_004.blend"}
        found = savenames.next_version("/d/model.blend", present(taken)).replace("\\", "/")
        self.assertEqual(found, "/d/model_003.blend")
        found = savenames.next_version("/d/model_003.blend", present(taken)).replace("\\", "/")
        self.assertEqual(found, "/d/model_005.blend")

    def test_a_free_name_is_kept_and_a_taken_one_gets_a_number(self):
        self.assertEqual(savenames.unique("/d", "a", ".stl", present(set())).replace("\\", "/"), "/d/a.stl")
        taken = {"/d/a.stl", "/d/a_001.stl"}
        self.assertEqual(savenames.unique("/d", "a", ".stl", present(taken)).replace("\\", "/"),
                         "/d/a_002.stl")

    def test_unsafe_characters_in_object_names_are_replaced(self):
        self.assertEqual(savenames.clean("Sphere.001"), "Sphere.001")
        self.assertEqual(savenames.clean('a/b:c*"d'), "a_b_c_d")
        self.assertEqual(savenames.clean("..."), "model")
        self.assertEqual(savenames.clean("Corpo di prova"), "Corpo di prova")

    def test_one_object_names_the_export_and_several_use_the_file_name(self):
        self.assertEqual(savenames.export_stem("/d/model_003.blend", ["Sphere"]), "model_003_Sphere")
        self.assertEqual(savenames.export_stem("/d/model_003.blend", ["A", "B"]), "model_003")
        self.assertEqual(savenames.export_stem("", ["Sphere"]), "model_Sphere")

    def test_the_default_folder_is_inside_documents_when_it_exists(self):
        self.assertEqual(savenames.default_folder("/h", lambda p: True).replace("\\", "/"),
                         "/h/Documents/VR Modeler")
        self.assertEqual(savenames.default_folder("/h", lambda p: False).replace("\\", "/"),
                         "/h/VR Modeler")

    def test_every_export_kind_has_an_extension(self):
        self.assertEqual({key for key, _ in file_actions.EXPORTS}, set(savenames.EXTENSIONS))


class FileCardTests(UiSession):
    def settings(self):
        self.step()
        self.click("ptab:Settings")
        self.step()

    def test_the_card_is_the_first_of_the_settings_page_and_says_the_file_is_not_saved(self):
        self.settings()
        items = self.items()
        self.assertEqual(items["filename"].label, "Not saved yet")
        for key in ("fileop:save", "fileop:version", "fileop:stl", "fileop:glb", "fileop:obj"):
            self.assertIn(key, items)
        self.assertEqual(items["fileop:version"].label, "Save new version")

    def test_a_saved_file_shows_its_name_and_a_star_when_it_has_unsaved_changes(self):
        self.scene.file_name = "model_003.blend"
        self.settings()
        self.assertEqual(self.items()["filename"].label, "model_003.blend")
        self.scene.file_dirty = True
        self.step()
        self.assertEqual(self.items()["filename"].label, "model_003.blend *")

    def test_each_button_asks_the_scene_for_its_operation_and_the_result_is_shown(self):
        self.settings()
        for key, name in (("fileop:save", "save"), ("fileop:version", "version"), ("fileop:stl", "stl"),
                          ("fileop:glb", "glb"), ("fileop:obj", "obj")):
            self.click(key)
            self.assertEqual(self.scene.file_calls[-1], name)
        self.step()
        self.assertEqual(self.items()["file-note"].label, "Saved model.blend in Documents")
        self.assertEqual(self.scene.undo_steps, [])
        self.assertIsNone(self.session.undo_log.last())

    def test_a_refusal_is_shown_too(self):
        self.scene.file_result = (False, "Nothing to export: select an object")
        self.settings()
        self.click("fileop:stl")
        self.step()
        self.assertEqual(self.items()["file-note"].label, "Nothing to export: select an object")

    def test_the_note_goes_away_when_the_page_is_closed(self):
        self.settings()
        self.click("fileop:save")
        self.click("ptab:Settings")
        self.step()
        self.click("ptab:Settings")
        self.step()
        self.assertNotIn("file-note", self.items())


class FileShortcutTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.session = Session(self.scene)
        self.t = 0

    def press(self):
        left = fakes.hand_at((0.5, 0.0, 0.5))
        for a in (1.0, 0.0):
            self.t += 1
            left.a = a
            self.session.step(fakes.frame(self.t, left=left))

    def test_both_are_in_the_list_of_actions_and_free_by_default(self):
        for action in ("save", "save_version"):
            self.assertIn(action, ACTION_KEYS)
            self.assertNotIn(action, self.session.prefs.shortcuts.values())

    def test_a_button_can_save_and_the_result_is_on_the_note(self):
        self.session.prefs.assign("left:a", "save")
        self.press()
        self.assertEqual(self.scene.file_calls, ["save"])
        self.assertEqual(self.session.tool_state.note, "Saved model.blend in Documents")

    def test_a_button_can_save_a_new_version(self):
        self.session.prefs.assign("left:a", "save_version")
        self.press()
        self.assertEqual(self.scene.file_calls, ["version"])
        self.assertEqual(self.scene.undo_steps, [])


if __name__ == "__main__":
    unittest.main()
