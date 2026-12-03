import unittest

from test_interface import UiSession
from test_menu import pointer_at
from vrmodeler.core import mathx, panel, silhouette


class PanelViewTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.step()

    def data(self):
        return self.session.view()["panel"]

    def at(self, x, y):
        origin, rot, scale = self.data()["pose"]
        return mathx.add(origin, mathx.q_rotate(rot, mathx.mul((x, y, 0.0), scale)))

    def test_the_view_carries_the_border_and_the_accent_of_the_mode(self):
        data = self.data()
        self.assertEqual(data["accent"], self.session.menu.last_state["mode"])
        self.assertTrue(silhouette.contains(data["border"], (0.0, -0.05)))
        self.assertEqual(self.session.view()["outline"], self.session.prefs.outline)

    def test_a_corner_beside_the_icons_is_not_the_panel(self):
        data = self.data()
        corner = (-panel.WIDTH / 2.0 + 0.01, -data["height"] + 0.01)
        self.step(pointer_at(self.at(*corner), trigger=1.0))
        self.assertIsNone(self.session.menu.pointer)
        self.assertIsNone(self.session.menu.hover)
        self.assertFalse(self.session.menu.capture)
        self.assertFalse(self.session.menu.covers("right"))

    def test_the_empty_space_between_two_icon_groups_is_not_the_panel(self):
        data = self.data()
        top = next(i for i in data["items"] if i.key == "ptab:Modifiers")
        low = next(i for i in data["items"] if i.key == "ptab:Look")
        middle = (top.rect[0] + 0.02, (top.rect[1] + low.rect[3]) / 2.0)
        self.step(pointer_at(self.at(*middle)))
        self.assertIsNone(self.session.menu.local)
        self.assertFalse(self.session.menu.covers("right"))

    def test_a_closed_icon_is_part_of_the_panel_and_can_be_hovered_and_pressed(self):
        self.step(pointer_at(self.at(*self.centre("ptab:Look")), trigger=1.0))
        self.assertTrue(self.session.menu.capture)
        self.assertEqual(self.session.menu.hover, "ptab:Look")
        self.step(pointer_at(self.at(*self.centre("ptab:Look"))))
        self.assertEqual(self.items()["ptab:Look"].value, 1.0)

    def test_a_press_on_the_empty_part_of_the_body_is_kept_by_the_panel(self):
        item = self.items()["title:Tool"]
        self.step(pointer_at(self.at(0.0, item.rect[3] + 0.002), trigger=1.0))
        self.assertTrue(self.session.menu.capture)
        self.assertIsNone(self.session.menu.hover)

    def test_the_border_follows_the_open_tab_when_a_page_changes(self):
        before = self.data()["border"]
        self.click("ptab:Settings")
        after = self.data()["border"]
        self.assertNotEqual(before, after)
        self.assertAlmostEqual(max(p[0] for p in after), panel.WIDTH / 2.0)
        self.assertAlmostEqual(max(p[0] for p in before), panel.BODY / 2.0)

    def centre(self, key):
        rect = self.items()[key].rect
        return (rect[0] + rect[2]) / 2.0, (rect[1] + rect[3]) / 2.0


if __name__ == "__main__":
    unittest.main()
