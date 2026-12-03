import unittest

from test_interface import UiSession

from vrmodeler.core.toolstate import ToolState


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
