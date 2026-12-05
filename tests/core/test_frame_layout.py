import unittest

from layoutkit import build, by_key, every_page

from vrmodeler.core import frame_layout, panel, silhouette, tabs
from vrmodeler.core.toolstate import MODE_TABS, UTILITIES


class TabTests(unittest.TestCase):
    def test_the_modes_are_a_column_of_big_tabs_on_the_left_of_the_body(self):
        items = by_key(build("OBJECT", "Object"))
        column = [items["mode:" + key] for key in ("OBJECT", "EDIT", "SCULPT")]
        for index, item in enumerate(column):
            self.assertEqual(item.kind, "bigtab")
            self.assertAlmostEqual(item.rect[0], -panel.WIDTH / 2.0)
            self.assertAlmostEqual(item.rect[2] - item.rect[0], panel.TAB_W)
            self.assertAlmostEqual(item.rect[3] - item.rect[1], panel.TAB_H)
            self.assertAlmostEqual(item.rect[3], -index * (panel.TAB_H + panel.TAB_GAP))
            self.assertLess(item.rect[2], -panel.BODY / 2.0)
        self.assertEqual([i.icon[1] for i in column], ["mode_object", "mode_edit", "mode_sculpt"])

    def test_the_utilities_are_split_between_the_top_and_the_bottom_of_the_right_column(self):
        built = build("OBJECT", "Object")
        items = by_key(built)
        top = [items["ptab:Images"], items["ptab:Modifiers"]]
        bottom = [items["ptab:Look"], items["ptab:Settings"]]
        for item in top + bottom:
            self.assertGreater(item.rect[0], panel.BODY / 2.0)
            self.assertAlmostEqual(item.rect[2], panel.WIDTH / 2.0)
        self.assertAlmostEqual(top[0].rect[3], 0.0)
        self.assertAlmostEqual(bottom[1].rect[1], -built.height)
        self.assertAlmostEqual(bottom[0].rect[3] - bottom[1].rect[3], panel.TAB_H + panel.TAB_GAP)
        self.assertGreater(top[1].rect[1], bottom[0].rect[3])

    def test_the_right_groups_never_touch_even_on_the_shortest_page(self):
        for mode, page, built in every_page():
            items = by_key(built)
            self.assertGreaterEqual(built.height, panel.MIN_HEIGHT - 1e-9)
            self.assertGreater(items["ptab:Modifiers"].rect[1], items["ptab:Look"].rect[3], page)

    def test_a_mode_tab_is_disabled_when_nothing_can_be_edited(self):
        built = frame_layout.layout({"mode": "OBJECT", "can_edit": False, "page": "Object",
                                     "tabs": ("Object",)})
        items = by_key(built)
        self.assertTrue(items["mode:OBJECT"].enabled)
        self.assertFalse(items["mode:SCULPT"].enabled)
        self.assertFalse(items["mode:EDIT"].enabled)

    def test_the_open_tab_is_the_one_merged_with_the_panel(self):
        items = by_key(build("SCULPT", "Brushes"))
        self.assertEqual([k for k, i in items.items() if i.kind == "bigtab" and i.value], ["mode:SCULPT"])
        items = by_key(build("SCULPT", "Modifiers"))
        self.assertEqual([k for k, i in items.items() if i.kind == "bigtab" and i.value],
                         ["ptab:Modifiers"])
        self.assertTrue(items["mode:SCULPT"].on)
        self.assertTrue(items["ptab:Modifiers"].on)
        self.assertFalse(items["ptab:Images"].on)

    def test_the_accent_follows_the_mode(self):
        for mode in MODE_TABS:
            self.assertEqual(build(mode, "Look").accent, mode)


class OutlineTests(unittest.TestCase):
    def middle(self, side, index, built):
        x0, y0, x1, y1 = tabs.rect_of(side, index, built.height)
        return (x0 + x1) / 2.0, (y0 + y1) / 2.0

    def test_the_border_wraps_the_body_and_the_open_left_tab(self):
        built = build("SCULPT", "Brushes")
        out = built.border
        self.assertAlmostEqual(min(p[0] for p in out), -panel.WIDTH / 2.0)
        self.assertAlmostEqual(max(p[0] for p in out), panel.BODY / 2.0)
        self.assertTrue(silhouette.contains(out, self.middle("L", 2, built)))
        self.assertFalse(silhouette.contains(out, self.middle("L", 0, built)))
        self.assertFalse(silhouette.contains(out, self.middle("R", 0, built)))
        self.assertTrue(silhouette.contains(out, (0.0, -0.05)))

    def test_the_border_wraps_the_open_utility_on_the_right(self):
        for index, name in enumerate(UTILITIES):
            built = build("EDIT", name)
            out = built.border
            self.assertAlmostEqual(max(p[0] for p in out), panel.WIDTH / 2.0)
            self.assertAlmostEqual(min(p[0] for p in out), -panel.BODY / 2.0)
            self.assertTrue(silhouette.contains(out, self.middle("R", index, built)), name)
            for other in range(len(UTILITIES)):
                if other != index:
                    self.assertFalse(silhouette.contains(out, self.middle("R", other, built)))

    def test_the_border_is_a_simple_shape_whose_size_is_the_body_plus_the_open_tab(self):
        for mode in MODE_TABS:
            for page in MODE_TABS[mode] + UTILITIES:
                built = build(mode, page)
                out = list(built.border)
                area = abs(silhouette.area(out))
                flat = silhouette.triangulate(out)
                covered = sum(abs(silhouette.area(flat[i:i + 3])) for i in range(0, len(flat), 3))
                self.assertAlmostEqual(area, covered, places=7, msg=page)
                body = panel.BODY * built.height
                self.assertGreater(area, body * 0.98, page)
                self.assertLess(area, body + (panel.TAB_W + panel.SEAM) * panel.TAB_H, page)

    def test_the_border_is_taller_than_it_is_wide_and_starts_at_the_top(self):
        for _, _, built in every_page():
            ys = [p[1] for p in built.border]
            self.assertAlmostEqual(max(ys), 0.0)
            self.assertAlmostEqual(min(ys), -built.height)

    def test_the_empty_corners_beside_the_tabs_are_not_the_panel(self):
        built = build("OBJECT", "Object")
        low = (-panel.WIDTH / 2.0 + 0.01, -built.height + 0.01)
        self.assertFalse(panel.on_panel(built.border, built.items, low))
        self.assertTrue(panel.on_panel(built.border, built.items, (0.0, -0.1)))
        inactive = by_key(built)["ptab:Settings"].rect
        centre = ((inactive[0] + inactive[2]) / 2.0, (inactive[1] + inactive[3]) / 2.0)
        self.assertTrue(panel.on_panel(built.border, built.items, centre))
        self.assertFalse(panel.on_panel(built.border, built.items, (0.3, 0.0)))


if __name__ == "__main__":
    unittest.main()
