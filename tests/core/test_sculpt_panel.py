import unittest

import fakes
from test_interface import UiSession
from vrmodeler.core import frame_layout, sculpt_actions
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
        tabs = [key for key in items if key.startswith("ptab:")]
        self.assertEqual(tabs, ["ptab:Brushes", "ptab:Mask", "ptab:Images", "ptab:Modifiers",
                                "ptab:Settings"])
        self.assertEqual(items["ptab:Modifiers"].icon, ("glyph", "wrench"))
        self.assertGreater(items["ptab:Images"].rect[3], 0.0 - 1.0)
        gap = items["ptab:Mask"].rect[1] - items["ptab:Images"].rect[3]
        self.assertGreater(gap, 0.01)
        self.click("ptab:Mask")
        self.click("maskop:invert")
        self.assertEqual(self.scene.edit_calls[-1], ("mask", "invert"))
        self.assertEqual(self.session.undo_log.last(), Entry("mask", 1))
        self.click("maskbrush")
        self.assertEqual(self.scene.brush["name"], "Mask")
        self.click("remesh")
        self.assertEqual(self.session.undo_log.last(), Entry("remesh", 1))
        self.click("voxel", 0.01)
        self.assertLess(self.scene.voxel, 0.0006)
        self.click("remesh")
        self.assertEqual(self.items()["note"].label, "Voxel too small")
        self.assertAlmostEqual(sculpt_actions.unit_voxel(sculpt_actions.voxel_unit(0.01)), 0.01)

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
