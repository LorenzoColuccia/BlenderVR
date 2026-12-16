import unittest

from test_interface import UiSession

from vrmodeler.core import modelpage


class XformMenuTests(UiSession):
    def test_choosing_a_transform_toggles_it_and_clears_the_shape(self):
        self.step()
        tools = self.session.tool_state
        self.click("prim:cube")
        self.click("xf:rotate")
        self.assertEqual((tools.xform, tools.place), ("rotate", None))
        self.assertTrue(self.items()["xf:rotate"].on)
        self.click("xf:rotate")
        self.assertIsNone(tools.xform)

    def test_choosing_a_shape_clears_the_transform(self):
        self.step()
        tools = self.session.tool_state
        self.click("xf:scale")
        self.click("prim:cube")
        self.assertEqual((tools.xform, tools.place), (None, "cube"))

    def test_the_transforms_are_icons_in_one_row_and_the_axis_row_follows_a_choice(self):
        self.step()
        tiles = [self.items()["xf:" + key] for key, _ in modelpage.XFORMS]
        self.assertEqual([t.icon for t in tiles], [("tool", key) for key, _ in modelpage.XFORMS])
        self.assertEqual(len({t.rect[1] for t in tiles}), 1)
        self.assertFalse([k for k in self.items() if k.startswith("xfaxis:")])
        self.click("xf:move")
        self.click("xfaxis:y")
        self.assertEqual(self.session.tool_state.xform_axis, "y")
        on = {k: i.on for k, i in self.items().items() if k.startswith("xfaxis:")}
        self.assertEqual(on, {"xfaxis:free": False, "xfaxis:x": False, "xfaxis:y": True,
                              "xfaxis:z": False})

    def test_the_hint_and_the_live_note_are_shown(self):
        self.step()
        self.click("xf:scale")
        self.assertEqual(self.items()["xhint"].label, modelpage.XHINTS["scale"])
        self.assertNotIn("xnote", self.items())
        self.session.tool_state.xform_note = "Scale x1.40"
        self.step()
        self.assertEqual(self.items()["xnote"].label, "Scale x1.40")

    def test_leaving_object_mode_lets_the_transform_go(self):
        self.step()
        self.click("xf:move")
        self.scene.sculpt_object = "Blob"
        self.step()
        self.assertIsNone(self.session.tool_state.xform)


if __name__ == "__main__":
    unittest.main()
