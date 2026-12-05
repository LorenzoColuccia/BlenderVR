import unittest

import fakes
from test_interface import UiSession
from test_menu import pointer_at
from vrmodeler.core import frame_layout, mathx, sculpt_actions, voxel
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry


class SculptPanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"

    def test_tab_strip_mask_page_and_remesh(self):
        self.step()
        items = self.items()
        switch = [key for key, item in items.items() if item.kind == "toggle" and key.startswith("ptab:")]
        self.assertEqual(switch, ["ptab:Brushes", "ptab:Mask"])
        side = [key for key, item in items.items() if item.kind == "bigtab" and key.startswith("ptab:")]
        self.assertEqual(side, ["ptab:Images", "ptab:Modifiers", "ptab:Look", "ptab:Settings"])
        self.assertEqual(items["ptab:Modifiers"].icon, ("glyph", "wrench"))
        self.click("ptab:Mask")
        self.click("maskop:invert")
        self.assertEqual(self.scene.edit_calls[-1], ("mask", "invert"))
        self.assertEqual(self.session.undo_log.last(), Entry("mask", 1))
        self.click("maskbrush")
        self.assertEqual(self.scene.brush["name"], "Mask")
        self.assertNotIn("remesh", self.items())
        self.click("ptab:Brushes")
        self.click("remesh")
        self.assertEqual(self.session.undo_log.last(), Entry("remesh", 1))
        self.click("voxel", 0.01)
        self.assertLess(self.scene.voxel, 0.0006)
        self.click("remesh")
        self.assertEqual(self.items()["note"].label, "Voxel too small")
        self.assertAlmostEqual(sculpt_actions.unit_voxel(sculpt_actions.voxel_unit(0.01)), 0.01)

    def test_the_voxel_slider_says_millimetres_and_the_expected_faces(self):
        self.step()
        self.assertEqual(self.items()["voxel"].label, "Voxel 1.0 cm  ~1.0k faces")
        self.click("voxel", 0.01)
        label = self.items()["voxel"].label
        self.assertTrue(label.startswith("Voxel 0.5 mm  ~3"), label)
        self.assertTrue(label.endswith("k faces"), label)
        self.scene.voxel = 0.02
        self.step()
        self.assertEqual(self.items()["voxel"].label, "Voxel 2.0 cm  ~250 faces")

    def test_the_lattice_shows_while_the_voxel_slider_is_hovered_or_dragged_only(self):
        self.step()
        self.assertIsNone(self.session.view()["voxel"])
        target = self.point("voxel", 0.3)
        self.step(pointer_at(target))
        found = self.session.view()["voxel"]
        self.assertEqual(found["center"], (0.0, 2.0, 1.0))
        self.assertEqual(found["cell"][0], (self.scene.voxel, 0.0, 0.0))
        self.step(pointer_at(self.point("remesh")))
        self.assertIsNone(self.session.view()["voxel"])
        self.step(pointer_at(target, trigger=1.0))
        self.step(pointer_at(self.point("remesh"), trigger=1.0))
        self.assertIsNotNone(self.session.view()["voxel"])
        self.step(pointer_at(self.point("remesh")))
        self.assertIsNone(self.session.view()["voxel"])

    def test_the_lattice_sits_at_the_last_spot_sculpted_and_follows_the_slider(self):
        self.session.sculpt.anchor = (0.3, 0.1, 0.5)
        self.step()
        self.click("voxel", 0.01)
        self.step(pointer_at(self.point("voxel", 0.5)))
        found = self.session.view()["voxel"]
        self.assertEqual(found["center"], (0.3, 0.1, 0.5))
        self.assertAlmostEqual(mathx.length(found["cell"][2]), self.scene.voxel)
        lines = voxel.segments(found)[0][1]
        self.assertEqual(len(lines), 216)

    def test_the_faces_are_asked_for_the_open_panel_and_not_for_the_status_badge(self):
        self.step()
        self.assertGreater(self.scene.faces_asked, 0)
        asked = self.scene.faces_asked
        self.session.menu.state(False)
        self.assertEqual(self.scene.faces_asked, asked)
        self.assertIn("voxel_faces", self.session.menu.state())

    def test_a_hand_on_the_panel_does_not_move_the_sculpt_anchor(self):
        self.scene.hit_distance = 1.0
        self.step()
        self.step(pointer_at(self.point("voxel", 0.5)))
        self.assertIsNone(self.session.sculpt.anchor)
        self.assertTrue(self.session.menu.covers("left"))
        self.assertTrue(self.session.menu.covers("right"))

    def test_object_mode_has_no_mask_tab(self):
        built = frame_layout.layout({"mode": "OBJECT", "tabs": ("Object", "Images"), "page": "Object"})
        self.assertNotIn("ptab:Mask", [i.key for i in built.items])


class LeftHandTests(unittest.TestCase):
    def test_left_trigger_does_nothing_and_has_no_ray(self):
        scene = fakes.FakeScene()
        scene.add("Blob", (0.0, 1.0, 1.0), radius=0.3)
        session = Session(scene)
        left = fakes.hand_at((0.0, 0.0, 1.0), trigger=1.0)
        session.step(Frame(t=1, left=left, right=fakes.Hand()))
        self.assertEqual(scene.selection, [])
        self.assertEqual(session.view()["ray"], {})


if __name__ == "__main__":
    unittest.main()
