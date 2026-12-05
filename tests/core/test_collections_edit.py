import unittest

from collectionkit import build, outliner
from layoutkit import by_key
from test_interface import UiSession

from vrmodeler.core.toolstate import COLLECTION


class EditPageTests(unittest.TestCase):
    def test_the_collection_eye_follows_the_collection_flag(self):
        info = outliner(2, show=False)
        items = by_key(build(1, COLLECTION, "C0", info=info))
        self.assertEqual(items["cshow"].icon, ("glyph", "eye_off"))
        self.assertFalse(items["cshow"].on)
        on = by_key(build(1, COLLECTION, "C0", info=outliner(2)))
        self.assertEqual(on["cshow"].icon, ("glyph", "eye"))

    def test_the_page_has_no_render_camera_and_has_the_delete_button(self):
        items = by_key(build(1, COLLECTION, "C0", info=outliner(2)))
        self.assertFalse([key for key in items if "render" in key])
        self.assertNotIn(("glyph", "render"), [item.icon for item in items.values()])
        self.assertIn("cdelete", items)
        self.assertEqual(items["cdelete"].label, "Delete this collection (objects move up)")

    def test_delete_needs_object_mode_and_never_works_on_the_scene_collection(self):
        for mode, extra, enabled in (("OBJECT", {}, True), ("SCULPT", {}, False),
                                     ("OBJECT", {"root": True}, False)):
            items = by_key(build(1, COLLECTION, "C0", mode=mode, info=outliner(2, **extra)))
            self.assertEqual(items["cdelete"].enabled, enabled, (mode, extra))


class CollectionEditActionTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.add("Cube", (1.0, 2.0, 1.0), radius=0.2)
        self.scene.groups = {"Collection": ["Cube", "Blob"], "Props": []}
        self.scene.selection = ["Blob"]
        self.step()

    def keys(self):
        return list(self.items())

    def test_the_collection_eye_pushes_an_undo_step(self):
        self.click("coll:Collection")
        self.click("cshow")
        self.assertIn("Hide Collection", self.scene.undo_steps)

    def test_delete_removes_the_collection_and_opens_the_one_that_got_the_objects(self):
        self.scene.groups = {"Scene Collection": ["Blob"], "Props": ["Cube"]}
        self.step()
        self.click("coll:Props")
        self.click("cdelete")
        self.assertIn(("delete", "Props"), self.scene.group_calls)
        self.assertNotIn("Props", self.scene.groups)
        self.assertIn("Delete Collection", self.scene.undo_steps)
        self.assertEqual(self.session.menu.last_state["collection"], "Scene Collection")
        self.assertIn("osel:Cube", self.keys())
        self.assertNotIn("coll:Props", self.keys())

    def test_deleting_an_empty_collection_with_an_empty_scene_collection_closes_the_page(self):
        self.scene.groups = {"Props": []}
        self.scene.root_group = "Scene Collection"
        self.step()
        self.click("coll:Props")
        self.click("cdelete")
        self.assertNotIn("Props", self.scene.groups)
        self.assertNotEqual(self.session.menu.last_state["page"], COLLECTION)

    def test_a_refused_delete_changes_nothing_and_pushes_no_step(self):
        self.scene.sculpt_object = "Blob"
        self.step()
        self.click("coll:Collection")
        self.assertFalse(self.items()["cdelete"].enabled)
        self.click("cdelete")
        self.assertIn("Collection", self.scene.groups)
        self.assertNotIn("Delete Collection", self.scene.undo_steps)


if __name__ == "__main__":
    unittest.main()
