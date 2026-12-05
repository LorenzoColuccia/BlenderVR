import unittest

from test_interface import UiSession

from vrmodeler.core import frame_layout, panel
from vrmodeler.core.toolstate import MODE_TABS, UTILITIES, ToolState

FILES = {"folder": "C:\\", "page": 0, "pages": 1, "error": None, "can_up": False,
         "sort": "name", "places": [("Home", "")], "entries": []}
SCULPT = {"mode": "SCULPT", "tool": "brush", "brush": "Draw", "radius": 0.04, "strength": 0.5,
          "direction": "ADD", "mirror": (False, False, False), "can_edit": True}


def build(mode, page, **extra):
    state = dict(SCULPT if mode == "SCULPT" else {"mode": mode, "can_edit": True},
                 page=page, tabs=MODE_TABS[mode], files=FILES, **extra)
    return frame_layout.layout(state)


def keys(built):
    return [item.key for item in built.items]


def region(built, name):
    return next(rect for key, rect in built.regions if key == name)


class HeaderTests(unittest.TestCase):
    def test_utilities_have_their_own_block_between_the_modes_and_the_close_button(self):
        built = build("OBJECT", "Object")
        items = {item.key: item for item in built.items}
        for name in UTILITIES:
            self.assertGreaterEqual(items["ptab:" + name].rect[1], -panel.HEADER)
        modes = [items[key] for key in ("mode:OBJECT", "mode:SCULPT", "mode:EDIT")]
        first = items["ptab:Images"]
        self.assertLess(max(item.rect[2] for item in modes), first.rect[0])
        self.assertLess(items["ptab:Settings"].rect[2], items["close"].rect[0])
        dock = region(built, "dock")
        for name in UTILITIES:
            rect = items["ptab:" + name].rect
            self.assertTrue(dock[0] < rect[0] and rect[2] < dock[2])
        self.assertTrue(all(item.rect[2] < dock[0] for item in modes))
        self.assertGreater(items["close"].rect[0], dock[2])

    def test_the_dock_does_not_move_when_the_mode_or_the_page_changes(self):
        reference = region(build("OBJECT", "Object"), "dock")
        for mode, page in (("SCULPT", "Brushes"), ("EDIT", "Mesh"), ("SCULPT", "Images")):
            self.assertEqual(region(build(mode, page), "dock"), reference)

    def test_only_the_open_utility_is_highlighted(self):
        built = build("SCULPT", "Modifiers")
        on = [item.key for item in built.items if item.key.startswith("ptab:") and item.on]
        self.assertEqual(on, ["ptab:Modifiers"])
        built = build("SCULPT", "Brushes")
        self.assertFalse(any(item.on for item in built.items
                             if item.key.startswith("ptab:") and item.label in UTILITIES))

    def test_selection_modes_are_in_the_tool_row_of_edit_mode(self):
        built = build("EDIT", "Mesh", select_mode=(False, True, False))
        items = {item.key: item for item in built.items}
        self.assertEqual([items[f"smode:{i}"].on for i in range(3)], [False, True, False])
        self.assertTrue(all(items[f"smode:{i}"].rect[3] <= -panel.HEADER for i in range(3)))
        self.assertIn("toolheader", [key for key, _ in built.regions])


class AreaTests(unittest.TestCase):
    def test_a_utility_page_replaces_the_tools_and_the_page_tabs(self):
        work = keys(build("SCULPT", "Brushes"))
        self.assertIn("tool:brush", work)
        self.assertIn("radius", work)
        self.assertIn("ptab:Mask", work)
        utility = keys(build("SCULPT", "Images"))
        for gone in ("tool:brush", "radius", "strength", "ptab:Brushes", "ptab:Mask", "brush:Draw"):
            self.assertNotIn(gone, utility)
        self.assertIn("files:up", utility)
        self.assertIn("ptab:Images", utility)
        self.assertIn("close", utility)

    def test_a_utility_page_uses_the_whole_width(self):
        built = build("SCULPT", "Images")
        names = [key for key, _ in built.regions]
        self.assertNotIn("tabs", names)
        self.assertNotIn("toolbar", names)
        self.assertEqual(region(built, "body")[0], -panel.WIDTH / 2.0)
        self.assertEqual(region(built, "body")[2], panel.WIDTH / 2.0)

    def test_modes_with_one_page_have_no_tab_strip_and_a_wide_body(self):
        for mode, page in (("OBJECT", "Object"), ("EDIT", "Mesh")):
            built = build(mode, page)
            self.assertEqual([key for key in keys(built) if key.startswith("ptab:")],
                             ["ptab:" + name for name in UTILITIES])
            self.assertNotIn("tabs", [key for key, _ in built.regions])
            self.assertEqual(region(built, "body")[2], panel.WIDTH / 2.0)
        sculpt = build("SCULPT", "Brushes")
        self.assertIn("tabs", [key for key, _ in sculpt.regions])

    def test_the_panel_stays_a_closed_rectangle_on_every_page(self):
        for mode in MODE_TABS:
            for page in MODE_TABS[mode] + UTILITIES:
                built = build(mode, page)
                panel_rect = region(built, "panel")
                self.assertAlmostEqual(-panel_rect[1], built.height)
                self.assertEqual(region(built, "header")[3], 0.0)
                self.assertEqual(region(built, "footer")[1], panel_rect[1])


class StateTests(unittest.TestCase):
    def test_a_utility_is_a_page_apart_from_the_pages_of_the_mode(self):
        tools = ToolState()
        tools.sync("SCULPT")
        tools.open_page("Mask")
        self.assertEqual(tools.current_page(), "Mask")
        tools.open_page("Settings")
        self.assertEqual(tools.current_page(), "Settings")
        tools.open_page("Settings")
        self.assertEqual(tools.current_page(), "Mask")
        tools.open_page("Images")
        tools.open_page("Modifiers")
        self.assertEqual(tools.current_page(), "Modifiers")
        tools.open_page("Brushes")
        self.assertEqual(tools.current_page(), "Brushes")

    def test_a_mode_change_from_a_shortcut_keeps_the_utility_open(self):
        tools = ToolState()
        tools.open_page("Settings")
        tools.sync("EDIT")
        self.assertEqual(tools.current_page(), "Settings")
        tools.open_page("Settings")
        self.assertEqual(tools.current_page(), "Mesh")

    def test_pages_of_other_modes_and_unknown_pages_are_ignored(self):
        tools = ToolState()
        tools.open_page("Mask")
        tools.open_page("Nope")
        self.assertEqual(tools.current_page(), "Object")
        tools.open_page("Images")
        tools.open_page("Mask")
        self.assertEqual(tools.current_page(), "Images")


class ClickTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"

    def test_the_header_buttons_open_and_close_a_utility_page(self):
        self.step()
        self.assertIn("tool:brush", self.items())
        self.click("ptab:Settings")
        self.assertIn("scset:*", self.items())
        self.assertNotIn("tool:brush", self.items())
        self.click("ptab:Settings")
        self.assertIn("tool:brush", self.items())
        self.assertNotIn("scset:*", self.items())

    def test_one_utility_replaces_another(self):
        self.step()
        self.click("ptab:Settings")
        self.click("ptab:Modifiers")
        self.assertNotIn("scset:*", self.items())
        self.assertTrue(self.items()["ptab:Modifiers"].on)
        self.assertFalse(self.items()["ptab:Settings"].on)

    def test_clicking_a_work_mode_returns_to_the_work_area(self):
        self.step()
        self.click("ptab:Images")
        self.assertNotIn("tool:brush", self.items())
        self.click("mode:SCULPT")
        self.assertIn("tool:brush", self.items())
        self.assertFalse(self.items()["ptab:Images"].on)


if __name__ == "__main__":
    unittest.main()
