import unittest
from unittest import mock

from bl import bpy
from shapekit import volume

from vrmodeler.blender import boolean_ops
from vrmodeler.blender.scene import BlenderScene


def cube(name, x, y=0.0, size=1.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(x, y, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    return obj


def pick(*objects):
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj in objects)
    bpy.context.view_layer.objects.active = objects[0]


def names():
    return sorted(o.name for o in bpy.data.objects)


class BooleanTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def test_bool_plus_merges_the_selected_object_with_the_one_it_touches(self):
        a = cube("A", 0.0)
        cube("B", 0.5)
        pick(a)
        done, text = boolean_ops.apply("UNION")
        self.assertTrue(done, text)
        self.assertEqual(text, "Bool +: A with B")
        self.assertEqual(names(), ["A"])
        self.assertAlmostEqual(volume(a), 1.5, places=5)
        self.assertEqual(boolean_ops.shape_ops.open_edges(a.data), 0)

    def test_bool_minus_cuts_the_second_object_out_of_the_first(self):
        a = cube("A", 0.0)
        cube("B", 0.5)
        pick(a)
        done, text = boolean_ops.apply("DIFFERENCE")
        self.assertTrue(done, text)
        self.assertEqual(names(), ["A"])
        self.assertAlmostEqual(volume(a), 0.5, places=5)

    def test_intersect_keeps_only_what_the_two_share(self):
        a = cube("A", 0.0)
        cube("B", 0.5)
        pick(a)
        self.assertTrue(boolean_ops.apply("INTERSECT")[0])
        self.assertAlmostEqual(volume(a), 0.5, places=5)

    def test_the_nearest_object_is_used_and_the_others_stay(self):
        a = cube("A", 0.0)
        cube("Near", 0.6)
        cube("Far", 6.0)
        pick(a)
        done, text = boolean_ops.apply("UNION")
        self.assertTrue(done, text)
        self.assertEqual(names(), ["A", "Far"])

    def test_a_second_selected_object_is_used_instead_of_the_nearest(self):
        a = cube("A", 0.0)
        cube("Near", 0.4)
        chosen = cube("Chosen", 0.0, 0.5)
        pick(a, chosen)
        done, text = boolean_ops.apply("UNION")
        self.assertTrue(done, text)
        self.assertEqual(text, "Bool +: A with Chosen")
        self.assertEqual(names(), ["A", "Near"])
        self.assertTrue(a.select_get())
        self.assertIs(bpy.context.view_layer.objects.active, a)

    def test_several_selected_objects_are_all_used(self):
        a, b, c = cube("A", 0.0), cube("B", 0.5), cube("C", -0.5)
        pick(a, b, c)
        done, text = boolean_ops.apply("UNION")
        self.assertTrue(done, text)
        self.assertEqual(names(), ["A"])
        self.assertAlmostEqual(volume(a), 2.0, places=5)

    def test_objects_that_are_close_but_apart_can_be_joined_but_not_subtracted(self):
        a = cube("A", 0.0)
        cube("B", 1.05)
        pick(a)
        self.assertEqual(boolean_ops.apply("DIFFERENCE"), (False, "The objects do not overlap"))
        self.assertEqual(names(), ["A", "B"])
        self.assertTrue(boolean_ops.apply("UNION")[0])
        self.assertAlmostEqual(volume(a), 2.0, places=5)

    def test_without_a_neighbour_or_a_selection_it_says_so(self):
        a = cube("A", 0.0)
        cube("Far", 9.0)
        pick(a)
        self.assertEqual(boolean_ops.apply("UNION"), (False, "No object near the selected one"))
        for obj in bpy.context.view_layer.objects:
            obj.select_set(False)
        self.assertEqual(boolean_ops.apply("UNION"), (False, "Select one mesh object first"))
        self.assertEqual(boolean_ops.apply("MERGE"), (False, "Boolean failed"))

    def test_an_empty_result_changes_nothing(self):
        small = cube("Small", 0.0, size=0.5)
        cube("Big", 0.0, size=2.0)
        pick(small)
        mesh, count = small.data, len(small.data.polygons)
        self.assertEqual(boolean_ops.apply("DIFFERENCE"), (False, "The result would be empty"))
        self.assertEqual(names(), ["Big", "Small"])
        self.assertIs(small.data, mesh)
        self.assertEqual(len(small.data.polygons), count)
        self.assertEqual([m.name for m in bpy.data.meshes if m.users == 0], [])

    def test_refusals_leave_both_objects_alone(self):
        a, b = cube("A", 0.0), cube("B", 0.5)
        pick(a)
        a.shape_key_add(name="Basis")
        self.assertEqual(boolean_ops.apply("UNION"), (False, "Shape keys are not supported"))
        a.shape_key_remove(a.data.shape_keys.key_blocks[0])
        twin = bpy.data.objects.new("Twin", a.data)
        bpy.context.scene.collection.objects.link(twin)
        self.assertEqual(boolean_ops.apply("UNION"), (False, "Mesh is shared with another object"))
        bpy.data.objects.remove(twin)
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(b.data)
        bmesh.ops.delete(bm, geom=bm.faces[:1], context="FACES_ONLY")
        bm.to_mesh(b.data)
        bm.free()
        self.assertEqual(boolean_ops.apply("UNION"), (False, "B is not a closed mesh"))
        with mock.patch.object(boolean_ops, "MAX_FACES", 4):
            self.assertEqual(boolean_ops.apply("UNION"), (False, "Too many faces for a Boolean"))
        self.assertEqual(names(), ["A", "B"])

    def test_it_needs_object_mode(self):
        a = cube("A", 0.0)
        cube("B", 0.5)
        pick(a)
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertEqual(boolean_ops.apply("UNION"), (False, "Booleans need Object Mode"))
        self.assertEqual(names(), ["A", "B"])

    def test_other_modifiers_stay_on_the_object_and_the_mesh_keeps_its_name(self):
        a = cube("A", 0.0)
        cube("B", 0.5)
        a.modifiers.new("Bevel", "BEVEL")
        pick(a)
        name = a.data.name
        self.assertTrue(boolean_ops.apply("UNION")[0])
        self.assertEqual([m.name for m in a.modifiers], ["Bevel"])
        self.assertTrue(a.modifiers[0].show_viewport)
        self.assertEqual(a.data.name, name)
        self.assertEqual([m.name for m in bpy.data.meshes if m.users == 0], [])
        self.assertEqual(len(bpy.data.meshes), 1)

    def test_the_scene_marks_the_surface_changed(self):
        scene = BlenderScene.__new__(BlenderScene)
        with mock.patch("vrmodeler.blender.scene_modeling.changed") as changed, \
                mock.patch.object(boolean_ops, "apply", return_value=(True, "ok")) as apply:
            self.assertEqual(scene.boolean("UNION"), (True, "ok"))
        apply.assert_called_once_with("UNION")
        changed.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
