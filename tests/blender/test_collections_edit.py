import unittest

from bl import bpy
from test_collections import prepare

from vrmodeler.blender import array_ops
from vrmodeler.blender.scene import BlenderScene


def listed(scene, name):
    return next(c for c in scene.collection_list() if c["name"] == name)


def fresh_object(name, *owners):
    obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    for owner in owners:
        owner.objects.link(obj)
    return obj


class CollectionEditTests(unittest.TestCase):
    def setUp(self):
        self.home = prepare()
        self.scene = BlenderScene()
        self.root = bpy.context.scene.collection

    def tearDown(self):
        self.scene.close()

    def layer(self, collection):
        return bpy.context.view_layer.layer_collection.children[collection.name]

    def test_the_scene_collection_eye_hides_and_shows_its_own_objects(self):
        loose = fresh_object("Loose", self.root)
        bpy.context.view_layer.update()
        entry = listed(self.scene, "Scene Collection")
        self.assertEqual((entry["root"], entry["show"], entry["render"]), (True, True, True))
        self.assertTrue(self.scene.collection_show("Scene Collection", False))
        bpy.context.view_layer.update()
        self.assertFalse(loose.visible_get())
        self.assertFalse(listed(self.scene, "Scene Collection")["show"])
        self.assertTrue(bpy.data.objects["Cube"].visible_get())
        self.assertTrue(self.scene.collection_show("Scene Collection", True))
        bpy.context.view_layer.update()
        self.assertTrue(loose.visible_get())
        self.assertTrue(listed(self.scene, "Scene Collection")["show"])

    def test_the_scene_collection_with_nothing_in_it_has_nothing_to_hide(self):
        self.assertFalse(self.scene.collection_show("Scene Collection", False))

    def test_showing_an_excluded_collection_brings_it_back(self):
        self.layer(self.home).exclude = True
        bpy.context.view_layer.update()
        self.assertFalse(listed(self.scene, "Main")["show"])
        self.assertTrue(self.scene.collection_show("Main", True))
        bpy.context.view_layer.update()
        self.assertFalse(self.layer(self.home).exclude)
        self.assertTrue(listed(self.scene, "Main")["show"])
        self.assertTrue(bpy.data.objects["Cube"].visible_get())

    def test_a_child_inside_a_hidden_parent_is_listed_as_hidden_and_showing_it_shows_the_parent(self):
        child = bpy.data.collections.new("Child")
        self.home.children.link(child)
        fresh_object("Inner", child)
        self.assertTrue(self.scene.collection_show("Main", False))
        bpy.context.view_layer.update()
        self.assertFalse(listed(self.scene, "Child")["show"])
        self.assertFalse(self.scene.collection_view("Child", 0, 5)["show"])
        self.assertTrue(self.scene.collection_show("Child", True))
        bpy.context.view_layer.update()
        self.assertTrue(listed(self.scene, "Main")["show"])
        self.assertTrue(listed(self.scene, "Child")["show"])
        self.assertTrue(bpy.data.objects["Inner"].visible_get())

    def test_hiding_a_child_leaves_the_parent_alone(self):
        child = bpy.data.collections.new("Child")
        self.home.children.link(child)
        self.assertTrue(self.scene.collection_show("Child", False))
        self.assertTrue(listed(self.scene, "Main")["show"])
        self.assertFalse(listed(self.scene, "Child")["show"])

    def test_the_collection_camera_switches_the_render_flag(self):
        self.assertTrue(listed(self.scene, "Main")["render"])
        self.assertTrue(self.scene.collection_render("Main", False))
        self.assertTrue(self.home.hide_render)
        self.assertFalse(listed(self.scene, "Main")["render"])
        self.assertFalse(self.scene.collection_view("Main", 0, 5)["render"])
        self.assertTrue(self.scene.collection_render("Main", True))
        self.assertFalse(self.home.hide_render)
        self.assertFalse(self.scene.collection_render("Missing", False))

    def test_the_scene_collection_camera_acts_on_its_own_objects(self):
        loose = fresh_object("Loose", self.root)
        self.assertTrue(self.scene.collection_render("Scene Collection", False))
        self.assertTrue(loose.hide_render)
        self.assertFalse(listed(self.scene, "Scene Collection")["render"])
        self.assertFalse(bpy.data.objects["Cube"].hide_render)
        self.assertTrue(self.scene.collection_render("Scene Collection", True))
        self.assertFalse(loose.hide_render)

    def test_delete_keeps_the_objects_in_the_parent_and_removes_the_collection(self):
        self.assertEqual(self.scene.collection_delete("Main"), "Scene Collection")
        self.assertNotIn("Main", bpy.data.collections)
        self.assertEqual(sorted(o.name for o in self.root.objects), ["Cube", "Zed", "apple"])
        self.assertTrue(listed(self.scene, "Scene Collection")["root"])
        self.assertEqual(listed(self.scene, "Scene Collection")["count"], 3)

    def test_delete_moves_the_objects_and_the_children_up_one_level(self):
        child = bpy.data.collections.new("Child")
        self.home.children.link(child)
        fresh_object("Inner", child)
        self.assertEqual(self.scene.collection_delete("Main"), "Scene Collection")
        self.assertIn(child, list(self.root.children))
        self.assertEqual([o.name for o in child.objects], ["Inner"])
        nested = bpy.data.collections.new("Nested")
        child.children.link(nested)
        self.assertEqual(self.scene.collection_delete("Child"), "Scene Collection")
        self.assertIn("Inner", self.root.objects)
        self.assertIn(nested, list(self.root.children))

    def test_delete_of_a_nested_collection_goes_to_its_parent(self):
        child = bpy.data.collections.new("Child")
        self.home.children.link(child)
        fresh_object("Inner", child)
        self.assertEqual(self.scene.collection_delete("Child"), "Main")
        self.assertIn("Inner", self.home.objects)
        self.assertNotIn("Child", bpy.data.collections)

    def test_delete_does_not_double_link_an_object_that_is_in_two_collections(self):
        other = bpy.data.collections.new("Other")
        self.root.children.link(other)
        shared = bpy.data.objects["Cube"]
        other.objects.link(shared)
        self.assertEqual(self.scene.collection_delete("Main"), "Scene Collection")
        self.assertEqual(sorted(c.name for c in shared.users_collection), ["Other", "Scene Collection"])

    def test_delete_takes_the_hidden_array_pivots_along(self):
        pivot = fresh_object("Pivot", self.home)
        pivot["vrm_pivot"] = True
        self.assertTrue(array_ops.hidden(pivot))
        self.assertEqual(self.scene.collection_delete("Main"), "Scene Collection")
        self.assertIn("Pivot", self.root.objects)

    def test_delete_refuses_the_scene_collection_a_missing_one_and_sculpt_mode(self):
        self.assertIsNone(self.scene.collection_delete("Scene Collection"))
        self.assertIsNone(self.scene.collection_delete("Missing"))
        bpy.ops.mesh.primitive_cube_add()
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertIsNone(self.scene.collection_delete("Main"))
        self.assertIn("Main", bpy.data.collections)
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_delete_of_the_active_collection_leaves_a_valid_active_one(self):
        self.assertTrue(self.scene.collection_activate("Main"))
        self.assertEqual(self.scene.collection_delete("Main"), "Scene Collection")
        active = bpy.context.view_layer.active_layer_collection
        self.assertIsNotNone(active)
        self.assertNotEqual(active.name, "Main")


if __name__ == "__main__":
    unittest.main()
