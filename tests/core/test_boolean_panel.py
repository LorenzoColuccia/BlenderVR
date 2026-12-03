import unittest

from test_interface import UiSession, overlapping

from vrmodeler.core import boolean_actions, frame_layout, panel, shortcuts
from vrmodeler.core.undolog import Entry


class BooleanPanelTests(UiSession):
    def test_the_object_page_has_three_boolean_buttons(self):
        self.step()
        items = self.items()
        self.assertEqual([items[k].label for k in ("bool:UNION", "bool:DIFFERENCE", "bool:INTERSECT")],
                         ["Bool +", "Bool -", "Intersect"])
        self.assertTrue(all(items[k].enabled for k in ("bool:UNION", "bool:DIFFERENCE")))
        self.assertIn("hint", items)
        self.assertNotIn("note", items)

    def test_a_button_runs_the_boolean_with_one_undo_entry(self):
        self.step()
        self.click("bool:DIFFERENCE")
        self.assertEqual(self.scene.booleans, ["DIFFERENCE"])
        self.assertEqual(self.scene.undo_steps, ["Bool -"])
        self.assertEqual(self.session.undo_log.last(), Entry("object", 1))
        self.step()
        self.assertEqual(self.items()["note"].label, "Bool +: A with B")

    def test_a_refusal_is_shown_and_costs_no_undo_step(self):
        self.scene.boolean_result = (False, "No object near the selected one")
        self.step()
        self.click("bool:UNION")
        self.assertEqual(self.scene.booleans, ["UNION"])
        self.assertEqual(self.scene.undo_steps, [])
        self.assertIsNone(self.session.undo_log.last())
        self.step()
        self.assertEqual(self.items()["note"].label, "No object near the selected one")
        self.scene.boolean_result = (True, None)
        self.click("bool:UNION")
        self.step()
        self.assertNotIn("note", self.items())

    def test_the_buttons_are_off_without_a_mesh(self):
        state = {"mode": "OBJECT", "can_edit": False, "page": "Object", "tabs": ("Object",)}
        items = {i.key: i for i in frame_layout.layout(state).items}
        self.assertFalse(any(items[k].enabled for k in ("bool:UNION", "bool:DIFFERENCE")))

    def test_the_page_fits_with_a_long_note(self):
        state = {"mode": "OBJECT", "can_edit": True, "page": "Object", "tabs": ("Object",),
                 "bool_note": "Bool -: Cube.001 with Sphere, Sphere.001, Cylinder"}
        built = frame_layout.layout(state)
        self.assertIsNone(overlapping(built.items))
        self.assertTrue(all(-built.height <= i.rect[1] and i.rect[3] <= 0.0 and
                            -panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                            for i in built.items))


class BooleanShortcutTests(UiSession):
    def test_the_controller_buttons_can_run_both_operations(self):
        self.assertIn(("bool_add", "Bool +"), shortcuts.ACTIONS)
        self.assertIn(("bool_sub", "Bool -"), shortcuts.ACTIONS)
        shortcuts.execute(self.session, "bool_add", "right")
        shortcuts.execute(self.session, "bool_sub", "left")
        self.assertEqual(self.scene.booleans, ["UNION", "DIFFERENCE"])
        self.assertEqual(self.scene.undo_steps, ["Bool +", "Bool -"])
        self.assertEqual(self.session.undo_log.last(), Entry("object", 1))

    def test_outside_object_mode_it_only_leaves_a_note(self):
        self.scene.sculpt_object = "Blob"
        shortcuts.execute(self.session, "bool_add", "right")
        self.assertEqual(self.scene.booleans, [])
        self.assertEqual(self.session.tool_state.bool_note, boolean_actions.NEED_OBJECT)

    def test_a_saved_assignment_to_a_boolean_survives(self):
        prefs = shortcuts.Preferences({"shortcuts": {"left:b": "bool_add", "right:b": "bool_sub"}})
        self.assertEqual((prefs.shortcuts["left:b"], prefs.shortcuts["right:b"]), ("bool_add", "bool_sub"))


if __name__ == "__main__":
    unittest.main()
