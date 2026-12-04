import unittest

from bl import bpy

from vrmodeler.blender import collection_bridge as bridge
from vrmodeler.blender.scene import BlenderScene


def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    home = bpy.data.collections.new("Main")
    scene.collection.children.link(home)
    for name in ("Cube", "apple", "Zed"):
        mesh = bpy.data.meshes.new(name)
        obj = bpy.data.objects.new(name, mesh)
        home.objects.link(obj)
    bpy.context.view_layer.update()
    return home


class CollectionBridgeTests(unittest.TestCase):
    def setUp(self):
        self.home = prepare()
        self.scene = BlenderScene()

    def tearDown(self):
        self.scene.close()

    def test_the_list_has_the_collections_and_skips_an_empty_scene_collection(self):
        names = [c["name"] for c in self.scene.collection_list()]
        self.assertEqual(names, ["Main"])
        bpy.context.scene.collection.objects.link(bpy.data.objects["Cube"])
        names = [c["name"] for c in self.scene.collection_list()]
        self.assertEqual(names, ["Scene Collection", "Main"])

    def test_the_list_reports_count_colour_visibility_and_the_active_collection(self):
        self.home.color_tag = "COLOR_04"
        entry = self.scene.collection_list()[0]
        self.assertEqual((entry["count"], entry["color"], entry["show"]), (3, "COLOR_04", True))
        self.assertFalse(entry["active"])
        self.assertTrue(self.scene.collection_activate("Main"))
        self.assertTrue(self.scene.collection_list()[0]["active"])
        self.assertTrue(self.scene.collection_activate(""))
        self.assertFalse(self.scene.collection_list()[0]["active"])

    def test_nested_collections_are_listed_after_their_parents(self):
        child = bpy.data.collections.new("Child")
        self.home.children.link(child)
        names = [c["name"] for c in self.scene.collection_list()]
        self.assertEqual(names, ["Main", "Child"])

    def test_the_view_sorts_names_ignoring_case_and_pages_the_rows(self):
        info = self.scene.collection_view("Main", 0, 2)
        self.assertEqual([r["name"] for r in info["rows"]], ["apple", "Cube"])
        self.assertEqual((info["total"], info["start"]), (3, 0))
        info = self.scene.collection_view("Main", 2, 2)
        self.assertEqual([r["name"] for r in info["rows"]], ["Zed"])
        self.assertEqual(self.scene.collection_view("Main", 50, 2)["start"], 2)
        self.assertIsNone(self.scene.collection_view("Nope", 0, 2))

    def test_a_row_tells_the_type_with_images_apart(self):
        empty = bpy.data.objects.new("Ref", None)
        empty.empty_display_type = "IMAGE"
        self.home.objects.link(empty)
        rows = {r["name"]: r for r in self.scene.collection_view("Main", 0, 10)["rows"]}
        self.assertEqual(rows["Ref"]["type"], "IMAGE")
        self.assertEqual(rows["Cube"]["type"], "MESH")

    def test_select_makes_the_object_the_only_selected_and_active(self):
        self.assertTrue(self.scene.collection_select("Cube"))
        self.assertTrue(self.scene.collection_select("Zed"))
        self.assertEqual(self.scene.selected(), ["Zed"])
        rows = {r["name"]: r for r in self.scene.collection_view("Main", 0, 10)["rows"]}
        self.assertTrue(rows["Zed"]["selected"])
        self.assertTrue(rows["Zed"]["active"])
        self.assertFalse(rows["Cube"]["selected"])

    def test_a_hidden_or_unselectable_object_is_not_selected(self):
        bpy.data.objects["Cube"].hide_set(True)
        self.assertFalse(self.scene.collection_select("Cube"))
        bpy.data.objects["apple"].hide_select = True
        self.assertFalse(self.scene.collection_select("apple"))
        self.assertFalse(self.scene.collection_select("Missing"))

    def test_the_eye_hides_in_the_view_layer_and_the_camera_in_the_render(self):
        self.assertTrue(self.scene.object_visibility("Cube", "viewport", False))
        self.assertTrue(bpy.data.objects["Cube"].hide_get())
        rows = {r["name"]: r for r in self.scene.collection_view("Main", 0, 10)["rows"]}
        self.assertFalse(rows["Cube"]["show"])
        self.assertTrue(rows["Cube"]["render"])
        self.assertTrue(self.scene.object_visibility("Cube", "viewport", True))
        self.assertFalse(bpy.data.objects["Cube"].hide_get())
        self.assertTrue(self.scene.object_visibility("Zed", "render", False))
        self.assertTrue(bpy.data.objects["Zed"].hide_render)
        self.assertFalse(self.scene.object_visibility("Missing", "render", False))

    def test_the_collection_eye_hides_its_objects(self):
        self.assertTrue(self.scene.collection_show("Main", False))
        self.assertFalse(self.scene.collection_list()[0]["show"])
        bpy.context.view_layer.update()
        self.assertFalse(bpy.data.objects["Cube"].visible_get())
        self.assertTrue(self.scene.collection_show("Main", True))
        self.assertTrue(self.scene.collection_list()[0]["show"])
        bpy.context.view_layer.update()
        self.assertTrue(bpy.data.objects["Cube"].visible_get())
        self.assertFalse(self.scene.collection_show("Scene Collection", False))
        self.assertFalse(self.scene.collection_show("Missing", False))

    def test_new_makes_a_collection_under_the_scene_with_a_free_name(self):
        first = self.scene.collection_new()
        second = self.scene.collection_new()
        self.assertEqual((first, second), ("Collection", "Collection.001"))
        names = [c["name"] for c in self.scene.collection_list()]
        self.assertEqual(names, ["Main", "Collection", "Collection.001"])
        self.assertIn(bpy.data.collections["Collection"], list(bpy.context.scene.collection.children))

    def test_move_takes_the_selected_objects_out_of_their_collections(self):
        target = self.scene.collection_new()
        self.scene.collection_select("Cube")
        self.assertTrue(self.scene.collection_move(target))
        self.assertEqual([o.name for o in bpy.data.collections[target].objects], ["Cube"])
        self.assertNotIn("Cube", [o.name for o in self.home.objects])
        self.assertEqual(len(bpy.data.objects["Cube"].users_collection), 1)
        self.scene.deselect_all()
        self.assertFalse(self.scene.collection_move(target))

    def test_move_to_the_collection_an_object_is_already_in_changes_nothing(self):
        self.scene.collection_select("Cube")
        self.assertTrue(self.scene.collection_move("Main"))
        self.assertEqual(len(self.home.objects), 3)

    def test_new_objects_land_in_the_active_collection(self):
        target = self.scene.collection_new()
        self.scene.collection_activate(target)
        self.assertTrue(self.scene.add_primitive("cube", (0.0, 0.0, 0.0), 0.2))
        self.assertEqual(len(bpy.data.collections[target].objects), 1)

    def test_nothing_is_changed_outside_object_mode(self):
        self.scene.collection_select("Cube")
        self.assertTrue(bridge.object_ops.object_mode())
        bpy.ops.object.mode_set(mode="SCULPT")
        try:
            self.assertFalse(self.scene.collection_select("Zed"))
            self.assertFalse(self.scene.collection_move("Main"))
        finally:
            bpy.ops.object.mode_set(mode="OBJECT")


if __name__ == "__main__":
    unittest.main()
