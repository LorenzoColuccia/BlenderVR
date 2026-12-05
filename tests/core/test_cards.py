import itertools
import unittest

from layoutkit import build, by_key, cards, every_page, titles

from vrmodeler.core import frame_layout, panel


class CardTests(unittest.TestCase):
    def test_every_page_is_a_column_of_cards_that_do_not_overlap(self):
        for mode, page, built in every_page():
            found = cards(built)
            self.assertTrue(found, page)
            for rect in found:
                self.assertGreaterEqual(rect[0], -panel.BODY / 2.0 + panel.PAD - 1e-9)
                self.assertLessEqual(rect[2], panel.BODY / 2.0 - panel.PAD + 1e-9)
                self.assertGreaterEqual(rect[1], -built.height)
            for first, second in itertools.pairwise(found):
                self.assertAlmostEqual(first[1] - second[3], panel.CARD_GAP, msg=page)

    def test_every_control_sits_in_a_card_or_in_the_page_switch_or_the_footer(self):
        for mode, page, built in every_page():
            found = cards(built)
            for item in built.items:
                if item.kind == "bigtab" or item.key in ("status", "fps", "close"):
                    continue
                if item.key.startswith("ptab:") and item.kind == "toggle":
                    continue
                if item.key in ("files:up", "path", "sort:name", "sort:newest", "madd",
                                "files:prev", "pageinfo", "files:next"):
                    continue
                centre = ((item.rect[0] + item.rect[2]) / 2.0, (item.rect[1] + item.rect[3]) / 2.0)
                self.assertTrue(any(c[0] <= centre[0] <= c[2] and c[1] <= centre[1] <= c[3]
                                    for c in found), (page, item.key))

    def test_no_two_items_overlap_on_any_page(self):
        for mode, page, built in every_page():
            for a in built.items:
                for b in built.items:
                    if a is not b:
                        self.assertFalse(a.rect[0] < b.rect[2] and b.rect[0] < a.rect[2]
                                         and a.rect[1] < b.rect[3] and b.rect[1] < a.rect[3],
                                         (page, a.key, b.key))

    def test_the_body_items_stay_inside_the_body_and_the_tabs_inside_the_outer_width(self):
        for mode, page, built in every_page():
            for item in built.items:
                limit = panel.WIDTH if item.kind == "bigtab" else panel.BODY
                self.assertGreaterEqual(item.rect[0], -limit / 2.0 - 1e-9, item.key)
                self.assertLessEqual(item.rect[2], limit / 2.0 + 1e-9, item.key)
                self.assertLessEqual(item.rect[3], 1e-9)
                self.assertGreaterEqual(item.rect[1], -built.height - 1e-9)

    def test_the_card_titles_name_the_groups_of_each_page(self):
        self.assertEqual(titles(build("SCULPT", "Brushes")), ["Tool", "Brushes", "Remesh"])
        self.assertEqual(titles(build("SCULPT", "Mask")),
                         ["Brush", "Paint mask", "Change mask", "Use mask"])
        self.assertEqual(titles(build("OBJECT", "Object")), ["Add Mesh", "Transform", "Origin", "Object", "Boolean", "Array"])
        self.assertEqual(titles(build("EDIT", "Mesh")), ["Select", "Tools", "Operations"])
        self.assertEqual(titles(build("OBJECT", "Images")), ["Places", "Files"])
        self.assertEqual(titles(build("OBJECT", "Settings")),
                         ["File", "Controller shortcuts", "Display", "Brushes", "Start view", "Panel"])
        self.assertEqual(titles(build("OBJECT", "Look")), ["Look", "Lens"])


class FooterTests(unittest.TestCase):
    def test_every_page_ends_with_the_status_the_rate_and_the_close_button(self):
        for mode, page, built in every_page():
            items = by_key(built)
            foot = [items[key] for key in ("status", "fps", "close")]
            self.assertEqual([i.rect[1] for i in foot], [foot[0].rect[1]] * 3, page)
            self.assertLess(foot[0].rect[3], min(c[1] for c in cards(built)) + 1e-9, page)
            self.assertLess(foot[2].rect[0], panel.BODY / 2.0)
            self.assertEqual(items["status"].label, "status")
            self.assertEqual(items["close"].icon, ("glyph", "remove"))
            self.assertGreater(foot[0].rect[1], -built.height)


class SculptPageTests(unittest.TestCase):
    def test_the_page_switch_is_a_full_width_row_above_the_cards(self):
        items = by_key(build("SCULPT", "Brushes"))
        switch = [items["ptab:Brushes"], items["ptab:Mask"]]
        self.assertTrue(switch[0].on)
        self.assertFalse(switch[1].on)
        self.assertEqual(switch[0].rect[1], switch[1].rect[1])
        self.assertAlmostEqual(switch[0].rect[0], -panel.BODY / 2.0 + panel.PAD)
        self.assertAlmostEqual(switch[1].rect[2], panel.BODY / 2.0 - panel.PAD)
        self.assertGreater(items["title:Tool"].rect[3], items["tool:brush"].rect[3])
        self.assertLess(switch[0].rect[1], 0.0)

    def test_modes_with_one_page_have_no_page_switch(self):
        for mode, page in (("OBJECT", "Object"), ("EDIT", "Mesh")):
            kinds = [i.kind for i in build(mode, page).items if i.key.startswith("ptab:")]
            self.assertEqual(set(kinds), {"bigtab"})

    def test_the_tools_are_tiles_and_the_sliders_share_one_row(self):
        items = by_key(build("SCULPT", "Brushes", stabilizer=0.02))
        tools = [items["tool:" + k] for k in ("brush", "shape", "line_project", "line_trim")]
        second = [items["tool:" + k] for k in ("line_mask", "knife", "deform")]
        self.assertEqual({t.kind for t in tools + second}, {"tile"})
        self.assertEqual(len({round(t.rect[1], 6) for t in tools}), 1)
        self.assertEqual(len({round(t.rect[1], 6) for t in second}), 1)
        self.assertLess(second[0].rect[3], tools[0].rect[1])
        sliders = [items[k] for k in ("radius", "strength", "stabilize")]
        self.assertEqual(len({round(s.rect[1], 6) for s in sliders}), 1)
        self.assertLess(sliders[0].rect[2], sliders[1].rect[0])
        self.assertLess(sliders[1].rect[2], sliders[2].rect[0])
        self.assertLess(sliders[0].rect[3], tools[0].rect[1])

    def test_the_brushes_card_has_the_pages_of_the_catalog_in_its_title_row(self):
        built = build("SCULPT", "Brushes", expanded=False, catalog=[("Add", ["Draw", "Clay"])])
        items = by_key(built)
        title = items["title:Brushes"]
        for key in ("brushes:fav", "brushes:all"):
            self.assertGreater(items[key].rect[0], title.rect[2] - 1e-9)
            self.assertAlmostEqual(items[key].rect[3], title.rect[3])
        self.assertAlmostEqual(items["brushes:all"].rect[2], panel.BODY / 2.0 - panel.PAD - panel.CARD_PAD)
        tiles = [i for i in built.items if i.key.startswith("brush:")]
        self.assertEqual({t.lines for t in tiles}, {2})
        self.assertEqual({t.kind for t in tiles}, {"tile"})
        self.assertEqual(len({t.rect[0] for t in tiles}), 6)

    def test_the_remesh_card_is_only_on_the_brushes_page(self):
        self.assertIn("remesh", by_key(build("SCULPT", "Brushes")))
        self.assertNotIn("remesh", by_key(build("SCULPT", "Mask")))
        self.assertNotIn("remesh", by_key(frame_layout.layout(
            {"mode": "SCULPT", "page": "Brushes", "tool": "brush", "tabs": ("Brushes", "Mask")})))

    def test_the_edit_page_shows_the_selection_and_the_tools(self):
        built = build("EDIT", "Mesh", select_mode=(False, True, False), tool="bevel", segments=3)
        items = by_key(built)
        self.assertEqual([items[f"smode:{i}"].on for i in range(3)], [False, True, False])
        self.assertTrue(items["tool:bevel"].on)
        self.assertEqual(items["tool:extrude"].lines, 2)
        self.assertEqual(items["tool:extrude"].icon, ("tool", "extrude"))
        self.assertEqual(items["segments"].label, "Segments 3")


if __name__ == "__main__":
    unittest.main()
