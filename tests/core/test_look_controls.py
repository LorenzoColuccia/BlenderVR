import os
import tempfile
import types
import unittest

import fakes
from test_interface import UiSession
from test_menu import HEAD, palm_toward

from vrmodeler.core import look_actions, recording
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session


class LookControls(UiSession):
    def setUp(self):
        super().setUp()
        self.step()
        self.click("ptab:Look")
        self.scene.look_calls.clear()

    def test_the_tab_opens_the_page_and_shows_the_look_of_the_scene(self):
        items = self.items()
        self.assertTrue(items["ptab:Look"].on)
        self.assertEqual(items["ptab:Look"].icon, ("glyph", "look"))
        self.assertTrue(items["look:type:SOLID"].on)
        self.assertTrue(items["look:light:STUDIO"].on)
        self.assertEqual(items["look-name"].label, "Studio  1/3")
        self.assertNotIn("radius", items)

    def test_the_light_and_the_view_are_chosen_with_one_click(self):
        self.click("look:light:MATCAP")
        self.assertEqual(self.scene.look_calls, [("light", "MATCAP")])
        self.step()
        self.assertTrue(self.items()["look:light:MATCAP"].on)
        self.assertEqual(self.items()["look-name"].label, "Clay Brown  1/4")
        self.click("look:type:WIREFRAME")
        self.assertEqual(self.scene.look_calls[-1], ("type", "WIREFRAME"))

    def test_the_arrows_walk_the_list_and_wrap_around(self):
        self.click("look:light:MATCAP")
        self.click("look:step:1")
        self.step()
        self.assertEqual(self.items()["look-name"].label, "Clay Green  2/4")
        self.click("look:step:-1")
        self.click("look:step:-1")
        self.step()
        self.assertEqual(self.items()["look-name"].label, "Check Gradient  4/4")
        self.assertEqual([c for c in self.scene.look_calls if c[0] == "step"],
                         [("step", 1), ("step", -1), ("step", -1)])

    def test_color_and_effects_toggle_from_what_the_scene_reports(self):
        self.click("look:color:SINGLE")
        self.assertEqual(self.scene.look_calls[-1], ("color", "SINGLE"))
        self.click("look:fx:cavity")
        self.assertEqual(self.scene.look_calls[-1], ("cavity", True))
        self.step()
        self.assertTrue(self.items()["look:fx:cavity"].on)
        self.click("look:fx:cavity")
        self.assertEqual(self.scene.look_calls[-1], ("cavity", False))
        self.click("look:fx:floor")
        self.assertEqual(self.scene.look_calls[-1], ("floor", False))
        self.click("look:world")
        self.assertEqual(self.scene.look_calls[-1], ("world", True))

    def test_a_disabled_control_does_nothing(self):
        self.click("look:type:WIREFRAME")
        self.scene.look_calls.clear()
        self.step()
        for key in ("look:color:SINGLE", "look:fx:cavity", "look:light:MATCAP", "look:step:1"):
            self.click(key)
        self.assertEqual(self.scene.look_calls, [])

    def test_reset_asks_the_scene_to_go_back(self):
        self.click("look:fx:outline")
        self.click("look:reset")
        self.assertEqual(self.scene.look_calls[-1], ("reset",))
        self.step()
        self.assertFalse(self.items()["look:fx:outline"].on)

    def test_the_page_is_only_read_while_it_is_open(self):
        asked = []
        original = self.scene.look_state
        self.scene.look_state = lambda: asked.append(1) or original()
        self.step()
        self.assertEqual(len(asked), 1)
        self.click("ptab:Look")
        asked.clear()
        self.step()
        self.assertEqual(asked, [])


class LookInRecordings(unittest.TestCase):
    def test_a_change_is_noted_with_the_look_it_produced(self):
        scene = fakes.FakeScene()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "rec.jsonl.gz")
            session = Session(scene, recorder=recording.Recorder(path, {}))
            fakes.open_menu(types.SimpleNamespace(session=session))
            session.tool_state.utility = "Look"
            session.step(Frame(t=0, head=HEAD, left=palm_toward(HEAD[0]), right=fakes.Hand()))
            item = next(i for i in session.view()["panel"]["items"] if i.key == "look:fx:xray")
            look_actions.on_look(session.menu, "fx:xray", item)
            session.close()
            notes = [n for n in recording.read(path).notes if n["k"] == "look"]
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0]["xray"])
        self.assertEqual(notes[0]["light"], "STUDIO")


if __name__ == "__main__":
    unittest.main()
