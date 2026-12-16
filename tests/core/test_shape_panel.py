import unittest

import fakes
from test_interface import UiSession, overlapping

from vrmodeler.core import frame_layout, pages, panel, shortcuts
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import BRUSH, SHAPE, ToolState


class ShapePanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.session.tool_state.choose(SHAPE)

    def test_the_toolbar_has_a_shape_tool_whose_icon_follows_the_kind(self):
        self.step()
        tool = self.items()["tool:shape"]
        self.assertEqual((tool.icon, tool.on), (("tool", "shape"), True))
        self.click("shape:cube")
        self.step()
        self.assertEqual(self.items()["tool:shape"].icon, ("tool", "shape_cube"))
        self.click("tool:brush")
        self.assertEqual(self.session.tool_state.tool, BRUSH)
        self.click("tool:shape")
        self.assertEqual(self.session.tool_state.tool, SHAPE)

    def test_the_settings_choose_kind_and_sign(self):
        self.step()
        items = self.items()
        self.assertEqual([items[k].on for k in ("shape:sphere", "shape:cube", "sign:add", "sign:subtract")],
                         [True, False, True, False])
        self.assertEqual(items["radius"].label, "Radius 5.0 cm")
        self.click("shape:cube")
        self.click("sign:subtract")
        self.assertEqual((self.session.tool_state.shape, self.session.tool_state.sign),
                         ("cube", "subtract"))
        items = self.items()
        self.assertEqual([items[k].on for k in ("shape:sphere", "shape:cube", "sign:add", "sign:subtract")],
                         [False, True, False, True])
        self.click("sign:add")
        self.click("shape:sphere")
        self.assertEqual((self.session.tool_state.shape, self.session.tool_state.sign),
                         ("sphere", "add"))

    def test_the_radius_slider_works_and_brush_only_controls_are_off(self):
        self.step()
        self.click("radius", 0.9)
        self.assertGreater(self.session.sculpt.radius, 0.05)
        self.assertFalse(self.items()["direction"].enabled)
        self.assertNotIn("strength", self.items())

    def test_the_status_badge_names_the_shape(self):
        state = {"mode": "SCULPT", "object": "Blob", "tool": SHAPE, "shape": "cube",
                 "sign": "subtract", "radius": 0.05}
        self.assertEqual(pages.status(state), "Sculpt Mode  |  Blob  |  Clay Cube Sub 5.0 cm")
        state.update(shape="sphere", sign="add", radius=0.123)
        self.assertEqual(pages.status(state), "Sculpt Mode  |  Blob  |  Clay Sphere Add 12.3 cm")

    def test_a_refusal_shows_as_a_note_under_the_voxel_row(self):
        self.step()
        self.assertNotIn("note", self.items())
        self.session.tool_state.note = "Mesh is not closed: Shape not applied"
        self.step()
        self.assertEqual(self.items()["note"].label, "Mesh is not closed: Shape not applied")


class ShapeLayoutTests(unittest.TestCase):
    def test_the_shape_page_fits_the_panel_without_overlaps(self):
        tools = ToolState()
        tools.sync("SCULPT")
        tools.choose(SHAPE)
        for shape in ("sphere", "cube"):
            state = {"mode": "SCULPT", "can_edit": True, "tool": SHAPE, "page": "Brushes",
                     "tabs": ("Brushes", "Mask"), "shape": shape, "sign": "add", "radius": 0.05,
                     "voxel": 0.01, "voxel_faces": 1000.0, "note": "Nothing changed",
                     "mirror": (False, False, False)}
            built = frame_layout.layout(state)
            self.assertIsNone(overlapping(built.items))
            for item in built.items:
                self.assertTrue(-panel.WIDTH / 2.0 <= item.rect[0] < item.rect[2] <= panel.WIDTH / 2.0)
                self.assertTrue(-built.height <= item.rect[1] < item.rect[3] <= 0.0, item.key)

    def test_the_tool_card_lists_clay_first_in_sculpt_mode(self):
        built = frame_layout.layout({"mode": "SCULPT", "tool": BRUSH, "page": "Brushes"})
        keys = [item.key for item in built.items if item.key.startswith("tool:")]
        self.assertEqual(keys[:2], ["tool:shape", "tool:brush"])
        self.assertEqual({i.key: i.label for i in built.items}["tool:shape"], "Clay")
        self.assertTrue(all(item.kind == "tile" for item in built.items
                            if item.key.startswith("tool:")))


class ShapeShortcutTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.session = Session(self.scene)
        self.session.step(fakes.frame(0))

    def run_action(self, action):
        shortcuts.execute(self.session, action, "left")

    def test_the_three_actions_toggle_tool_sign_and_kind(self):
        tools = self.session.tool_state
        self.run_action("shape_tool")
        self.assertEqual(tools.tool, SHAPE)
        self.run_action("shape_sign")
        self.run_action("shape_kind")
        self.assertEqual((tools.sign, tools.shape), ("subtract", "cube"))
        self.run_action("shape_sign")
        self.run_action("shape_kind")
        self.assertEqual((tools.sign, tools.shape), ("add", "sphere"))
        self.run_action("shape_tool")
        self.assertEqual(tools.tool, BRUSH)

    def test_the_actions_do_nothing_outside_sculpt_mode(self):
        self.scene.sculpt_object = None
        self.session.step(fakes.frame(1))
        for action in ("shape_tool", "shape_sign", "shape_kind"):
            self.run_action(action)
        tools = self.session.tool_state
        self.assertEqual((tools.tool, tools.sign, tools.shape), (BRUSH, "add", "sphere"))

    def test_next_tool_leaves_clay_for_the_brush(self):
        tools = self.session.tool_state
        self.run_action("next_tool")
        self.assertEqual(tools.tool, "line_project")
        tools.choose(SHAPE)
        self.run_action("next_tool")
        self.assertEqual(tools.tool, BRUSH)

    def test_a_button_bound_to_an_action_runs_it(self):
        for action in ("shape_tool", "shape_sign", "shape_kind"):
            self.assertIn(action, shortcuts.ACTION_KEYS)
        self.session.prefs.assign("left:a", "shape_sign")
        pressed = fakes.hand_at((0.0, 0.0, 1.0))
        pressed.a = 1.0
        self.session.step(fakes.frame(2, left=pressed))
        self.assertEqual(self.session.tool_state.sign, "subtract")
        self.session.step(fakes.frame(3, left=fakes.hand_at((0.0, 0.0, 1.0))))
        self.session.step(fakes.frame(4, left=pressed))
        self.assertEqual(self.session.tool_state.sign, "add")


if __name__ == "__main__":
    unittest.main()
