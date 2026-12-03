import unittest

from collectionkit import build, outliner, rail
from layoutkit import by_key, titles
from test_interface import overlapping

from vrmodeler.core import frame_layout, silhouette, tabs
from vrmodeler.core.toolstate import COLLECTION


class RailTests(unittest.TestCase):
    def test_the_right_side_lists_the_collections_then_plus_then_look_and_settings(self):
        keys = [i.key for i in rail(build(2))]
        self.assertEqual(keys, ["ptab:Images", "ptab:Modifiers", "coll:C0", "coll:C1", "collnew",
                                "ptab:Look", "ptab:Settings"])

    def test_without_collections_there_is_still_the_plus(self):
        keys = [i.key for i in rail(build(0))]
        self.assertEqual(keys, ["ptab:Images", "ptab:Modifiers", "collnew", "ptab:Look",
                                "ptab:Settings"])

    def test_every_tab_fits_without_overlaps_for_any_number_of_collections(self):
        for count in range(9):
            for page in ("Look", "Settings", "Object"):
                built = build(count, page)
                self.assertIsNone(overlapping(built.items), (count, page))
                for item in rail(built):
                    self.assertGreaterEqual(item.rect[1], -built.height - 1e-9)
                self.assertGreaterEqual(built.height, tabs.need(len(rail(built))) - 1e-9)

    def test_the_look_and_settings_tabs_stay_at_the_bottom_of_the_body(self):
        built = build(2)
        items = by_key(built)
        self.assertAlmostEqual(items["ptab:Settings"].rect[1], -built.height)
        self.assertLess(items["collnew"].rect[1], items["ptab:Modifiers"].rect[1])
        self.assertGreater(items["collnew"].rect[1], items["ptab:Look"].rect[3])

    def test_too_many_collections_leave_room_for_a_more_tab_and_the_plus(self):
        built = build(9)
        keys = [i.key for i in rail(built)]
        self.assertIn("collmore", keys)
        self.assertIn("collnew", keys)
        self.assertEqual(sum(k.startswith("coll:") for k in keys), built.shown)
        self.assertLess(built.shown, 9)

    def test_the_window_rotates_the_visible_collections(self):
        first = [i.key for i in rail(build(9, window=0)) if i.key.startswith("coll:")]
        later = [i.key for i in rail(build(9, window=3)) if i.key.startswith("coll:")]
        self.assertNotEqual(first, later)
        self.assertEqual(later[0], "coll:C3")
        wrapped = [i.key for i in rail(build(9, window=9)) if i.key.startswith("coll:")]
        self.assertEqual(wrapped, first)

    def test_a_collection_tab_uses_the_icon_with_its_colour_tag(self):
        state = {"mode": "OBJECT", "can_edit": True, "page": "Look", "tabs": ("Object",),
                 "collections": [{"name": "Red", "color": "COLOR_01"},
                                 {"name": "Plain", "color": "NONE"}]}
        items = by_key(frame_layout.layout(state))
        self.assertEqual(items["coll:Red"].icon, ("glyph", "collection_01"))
        self.assertEqual(items["coll:Plain"].icon, ("glyph", "collection"))
        self.assertEqual(items["collnew"].icon, ("glyph", "plus"))

    def test_the_open_collection_is_the_tab_merged_with_the_panel(self):
        built = build(3, COLLECTION, "C1", info=outliner())
        merged = [i.key for i in rail(built) if i.value]
        self.assertEqual(merged, ["coll:C1"])
        item = by_key(built)["coll:C1"]
        middle = ((item.rect[0] + item.rect[2]) / 2.0, (item.rect[1] + item.rect[3]) / 2.0)
        self.assertTrue(silhouette.contains(built.border, middle))
        for key in ("coll:C0", "coll:C2", "collnew"):
            other = by_key(built)[key]
            point = ((other.rect[0] + other.rect[2]) / 2.0, (other.rect[1] + other.rect[3]) / 2.0)
            self.assertFalse(silhouette.contains(built.border, point), key)

    def test_the_border_is_a_simple_shape_with_collections_open(self):
        for count in (0, 1, 3, 9):
            for name in ("C0", "C1", "C2", "C8"):
                built = build(count, COLLECTION, name, info=outliner())
                out = list(built.border)
                flat = silhouette.triangulate(out)
                covered = sum(abs(silhouette.area(flat[i:i + 3])) for i in range(0, len(flat), 3))
                self.assertAlmostEqual(abs(silhouette.area(out)), covered, places=7)

    def test_an_open_collection_hidden_by_the_window_merges_the_more_tab(self):
        built = build(9, COLLECTION, "C0", window=3, info=outliner())
        self.assertEqual([i.key for i in rail(built) if i.value], ["collmore"])

    def test_a_missing_collection_still_gives_a_page_and_a_border(self):
        built = build(1, COLLECTION, "Gone", info=None)
        self.assertEqual(titles(built), ["Collection"])
        self.assertTrue(built.border)


if __name__ == "__main__":
    unittest.main()
