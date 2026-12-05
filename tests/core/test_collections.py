import unittest

from collectionkit import build, outliner
from layoutkit import by_key, titles
from test_interface import UiSession

from vrmodeler.core.collectionpage import PAGE_ROWS
from vrmodeler.core.toolstate import COLLECTION, ToolState


class PageTests(unittest.TestCase):
    def test_the_card_has_the_collection_name_and_a_row_per_object(self):
        built = build(1, COLLECTION, "C0", info=outliner(3))
        items = by_key(built)
        self.assertEqual(titles(built), ["C0", "Selection"])
        for index in range(3):
            self.assertIn(f"osel:O{index}", items)
            self.assertIn(f"oshow:O{index}", items)
            self.assertIn(f"orender:O{index}", items)
        self.assertTrue(items["osel:O0"].on)
        self.assertFalse(items["osel:O1"].on)
        self.assertIn("cshow", items)
        self.assertNotIn("opage:1", items)

    def test_the_eye_and_camera_follow_the_object_flags(self):
        info = outliner(2)
        info["rows"][1].update(show=False, render=False)
        items = by_key(build(1, COLLECTION, "C0", info=info))
        self.assertEqual(items["oshow:O1"].icon, ("glyph", "eye_off"))
        self.assertFalse(items["oshow:O1"].on)
        self.assertFalse(items["orender:O1"].on)
        self.assertTrue(items["oshow:O0"].on)

    def test_a_long_list_has_a_pager(self):
        items = by_key(build(1, COLLECTION, "C0", info=outliner(20, start=PAGE_ROWS)))
        self.assertIn("opage:-1", items)
        self.assertIn("opage:1", items)
        self.assertTrue(items["opage:-1"].enabled)
        self.assertEqual(items["opage-label"].label, f"{PAGE_ROWS + 1}-{2 * PAGE_ROWS} of 20")
        last = by_key(build(1, COLLECTION, "C0", info=outliner(20, start=16)))
        self.assertFalse(last["opage:1"].enabled)

    def test_an_empty_collection_says_so(self):
        info = outliner(0)
        info["rows"] = []
        items = by_key(build(1, COLLECTION, "C0", info=info))
        self.assertEqual(items["empty"].label, "No objects")

    def test_selecting_and_moving_need_object_mode(self):
        for mode, enabled in (("OBJECT", True), ("SCULPT", False), ("EDIT", False)):
            items = by_key(build(1, COLLECTION, "C0", mode=mode, info=outliner(2),
                                 selected_count=1))
            self.assertEqual(items["osel:O0"].enabled, enabled, mode)
            self.assertEqual(items["cmove"].enabled, enabled, mode)
            self.assertTrue(items["oshow:O0"].enabled)

    def test_moving_needs_a_selection(self):
        items = by_key(build(1, COLLECTION, "C0", info=outliner(2), selected_count=0))
        self.assertFalse(items["cmove"].enabled)

    def test_the_active_collection_toggle_follows_the_state(self):
        items = by_key(build(1, COLLECTION, "C0", info=outliner(2, active=True)))
        self.assertTrue(items["cactive"].on)

    def test_names_with_colons_keep_the_whole_name_in_the_key(self):
        info = outliner(1)
        info["rows"][0]["name"] = "Part: left"
        items = by_key(build(1, COLLECTION, "C0", info=info))
        self.assertEqual(items["osel:Part: left"].label, "Part: left")


class ToolStateTests(unittest.TestCase):
    def test_opening_a_collection_shows_its_page_and_opening_it_again_closes_it(self):
        tools = ToolState()
        tools.open_collection("C0")
        self.assertEqual(tools.current_page(), COLLECTION)
        self.assertEqual(tools.collection, "C0")
        tools.open_collection("C1")
        self.assertEqual(tools.collection, "C1")
        self.assertEqual(tools.current_page(), COLLECTION)
        tools.open_collection("C1")
        self.assertNotEqual(tools.current_page(), COLLECTION)

    def test_another_page_replaces_the_collection_and_the_list_restarts(self):
        tools = ToolState()
        tools.open_collection("C0")
        tools.rows_from = 16
        tools.open_page("Look")
        self.assertEqual(tools.current_page(), "Look")
        tools.open_collection("C0")
        self.assertEqual(tools.rows_from, 0)


class ActionTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.add("Cube", (1.0, 2.0, 1.0), radius=0.2)
        self.scene.groups = {"Collection": ["Cube", "Blob"], "Props": []}
        self.scene.selection = ["Blob"]
        self.step()

    def keys(self):
        return list(self.items())

    def test_pressing_a_collection_opens_its_page_with_the_objects(self):
        self.click("coll:Collection")
        self.assertEqual(self.session.menu.last_state["page"], COLLECTION)
        self.assertIn("osel:Cube", self.keys())
        self.assertIn("osel:Blob", self.keys())
        self.assertTrue(self.items()["coll:Collection"].value)
        self.click("coll:Collection")
        self.assertNotIn("osel:Cube", self.keys())

    def test_the_plus_creates_a_collection_opens_it_and_pushes_an_undo_step(self):
        self.click("collnew")
        self.assertIn(("new", "Collection.002"), self.scene.group_calls)
        self.assertIn("coll:Collection.002", self.keys())
        self.assertEqual(self.session.menu.last_state["collection"], "Collection.002")
        self.assertIn("New Collection", self.scene.undo_steps)

    def test_pressing_an_object_name_selects_it(self):
        self.click("coll:Collection")
        self.click("osel:Cube")
        self.assertEqual(self.scene.selection, ["Cube"])
        self.assertTrue(self.items()["osel:Cube"].on)

    def test_the_eye_and_the_camera_toggle_visibility_and_push_undo_steps(self):
        self.click("coll:Collection")
        self.click("oshow:Cube")
        self.assertIn(("visibility", "Cube", "viewport", False), self.scene.group_calls)
        self.assertEqual(self.items()["oshow:Cube"].icon, ("glyph", "eye_off"))
        self.click("oshow:Cube")
        self.assertIn(("visibility", "Cube", "viewport", True), self.scene.group_calls)
        self.click("orender:Blob")
        self.assertIn(("visibility", "Blob", "render", False), self.scene.group_calls)
        self.assertIn("Hide Object", self.scene.undo_steps)
        self.assertIn("Show Object", self.scene.undo_steps)

    def test_the_collection_eye_hides_the_whole_collection(self):
        self.click("coll:Collection")
        self.click("cshow")
        self.assertIn(("show", "Collection", False), self.scene.group_calls)
        self.assertEqual(self.items()["cshow"].icon, ("glyph", "eye_off"))

    def test_move_selection_here_moves_the_selected_objects(self):
        self.click("coll:Props")
        self.click("cmove")
        self.assertEqual(self.scene.groups["Props"], ["Blob"])
        self.assertEqual(self.scene.groups["Collection"], ["Cube"])
        self.assertIn("Move to Collection", self.scene.undo_steps)
        self.assertIn("osel:Blob", self.keys())

    def test_new_objects_here_makes_the_collection_active_and_again_goes_back_to_the_scene(self):
        self.click("coll:Props")
        self.click("cactive")
        self.assertEqual(self.scene.active_group, "Props")
        self.assertTrue(self.items()["cactive"].on)
        self.click("cactive")
        self.assertEqual(self.scene.active_group, "")

    def test_the_pager_moves_by_a_page_and_stays_inside_the_list(self):
        self.scene.groups["Props"] = [f"P{i:02d}" for i in range(20)]
        self.click("coll:Props")
        self.assertIn("osel:P00", self.keys())
        self.assertNotIn("osel:P08", self.keys())
        self.click("opage:1")
        self.assertIn("osel:P08", self.keys())
        self.click("opage:1")
        self.click("opage:1")
        self.assertIn("osel:P16", self.keys())
        self.assertFalse(self.items()["opage:1"].enabled)
        self.click("opage:-1")
        self.assertIn("osel:P08", self.keys())

    def test_a_collection_deleted_meanwhile_shows_the_gone_page(self):
        self.click("coll:Props")
        del self.scene.groups["Props"]
        self.step()
        self.assertIn("empty", self.keys())

    def test_the_more_tab_moves_the_window_by_the_shown_collections(self):
        for index in range(10):
            self.scene.groups[f"Extra{index}"] = []
        self.step()
        before = [k for k in self.keys() if k.startswith("coll:")]
        self.click("collmore")
        after = [k for k in self.keys() if k.startswith("coll:")]
        self.assertNotEqual(before, after)
        self.assertEqual(self.session.menu.tools.window, len(before))

    def test_object_changes_are_refused_while_sculpting(self):
        self.scene.sculpt_object = "Blob"
        self.step()
        self.click("coll:Collection")
        self.assertFalse(self.items()["osel:Cube"].enabled)
        self.click("osel:Cube")
        self.assertEqual(self.scene.selection, ["Blob"])
        self.assertFalse(self.items()["cmove"].enabled)

