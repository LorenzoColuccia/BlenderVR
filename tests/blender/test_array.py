import unittest
from unittest import mock

import numpy as np
from bl import bpy
from mathutils import Vector

from vrmodeler.blender import array_ops, collection_bridge, object_ops
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import array_spec

CUBE = 8


def cube(name="A", size=1.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0.0, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    return obj


def points(obj):
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    found = np.array([tuple(v.co) for v in mesh.vertices])
    evaluated.to_mesh_clear()
    return found


def centres(obj):
    found = points(obj)
    return [tuple(round(float(c), 4) for c in found[i:i + CUBE].mean(axis=0))
            for i in range(0, len(found), CUBE)]


def put(**values):
    for prop, value in values.items():
        assert array_ops.set_value(prop, value)[0]


class ArrayTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = cube()

    def test_linear_array_spaces_the_copies_along_the_axis(self):
        self.assertEqual(array_ops.start("LINEAR"), (True, "Array Linear: 3 copies"))
        found = points(self.obj)
        self.assertEqual(len(found), 3 * CUBE)
        self.assertAlmostEqual(float(np.ptp(found[:, 0])), 1.0 + 2 * 1.25, places=5)
        self.assertAlmostEqual(float(np.ptp(found[:, 1])), 1.0, places=5)
        self.assertEqual(array_ops.state()["mode"], "LINEAR")

    def test_count_spacing_axis_and_flip_change_the_copies(self):
        array_ops.start("LINEAR")
        put(count=5, spacing=2.0, axis=1, sign=-1)
        self.assertEqual(centres(self.obj), [(0.0, -2.0 * i, 0.0) for i in range(5)])

    def test_circular_array_places_the_copies_on_a_ring(self):
        array_ops.start("CIRCULAR")
        put(count=4, radius=2.0, angle=360)
        self.assertEqual(array_ops.state()["axis"], 2)
        self.assertEqual(set(centres(self.obj)),
                         {(0.0, 0.0, 0.0), (-2.0, 2.0, 0.0), (-4.0, 0.0, 0.0), (-2.0, -2.0, 0.0)})

    def test_a_partial_ring_ends_on_the_chosen_angle(self):
        array_ops.start("CIRCULAR")
        put(count=3, radius=2.0, angle=180)
        self.assertEqual(centres(self.obj), [(0.0, 0.0, 0.0), (-2.0, 2.0, 0.0), (-4.0, 0.0, 0.0)])

    def test_flip_mirrors_the_ring_to_the_other_side(self):
        array_ops.start("CIRCULAR")
        put(count=4, radius=2.0, sign=-1)
        self.assertEqual(set(centres(self.obj)),
                         {(0.0, 0.0, 0.0), (2.0, 2.0, 0.0), (4.0, 0.0, 0.0), (2.0, -2.0, 0.0)})

    def test_the_radius_is_in_world_units_whatever_the_scale(self):
        self.obj.scale = (2.0, 2.0, 2.0)
        array_ops.start("CIRCULAR")
        put(count=4, radius=3.0)
        world = [self.obj.matrix_world @ Vector(c) for c in centres(self.obj)]
        far = max(w.length for w in world)
        self.assertAlmostEqual(far, 6.0, places=3)

    def test_the_pivot_exists_only_for_the_circular_mode(self):
        array_ops.start("CIRCULAR")
        pivot = array_ops.pivot_of(self.obj)
        self.assertEqual((pivot.type, pivot.parent, pivot.hide_get(), pivot.hide_select),
                         ("EMPTY", self.obj, True, True))
        array_ops.start("LINEAR")
        self.assertIsNone(array_ops.pivot_of(self.obj))
        self.assertEqual([o.name for o in bpy.data.objects], ["A"])
        self.assertEqual(array_ops.state()["axis"], 0)

    def test_the_size_for_the_radius_stays_the_size_of_the_mesh(self):
        array_ops.start("LINEAR")
        put(count=10)
        self.assertEqual(array_ops.state()["size"], 1.0)

    def test_remove_clears_the_modifier_the_pivot_and_the_stored_settings(self):
        array_ops.start("CIRCULAR")
        self.assertEqual(array_ops.remove(), (True, "Array removed"))
        self.assertEqual((len(self.obj.modifiers), list(bpy.data.objects), "vrm_array" in self.obj),
                         (0, [self.obj], False))
        self.assertIsNone(array_ops.state())

    def test_apply_turns_the_copies_into_real_geometry(self):
        array_ops.start("CIRCULAR")
        put(count=4, radius=2.0)
        before = set(centres(self.obj))
        self.assertEqual(array_ops.apply(), (True, "Array applied"))
        self.assertEqual((len(self.obj.modifiers), len(self.obj.data.vertices), len(bpy.data.objects)),
                         (0, 4 * CUBE, 1))
        self.assertEqual(set(centres(self.obj)), before)
        self.assertNotIn("vrm_array", self.obj)

    def test_apply_is_refused_for_a_mesh_with_shape_keys(self):
        self.obj.shape_key_add(name="Basis")
        array_ops.start("LINEAR")
        self.assertEqual(array_ops.apply(), (False, array_ops.CANNOT_APPLY))
        self.assertEqual(array_ops.state()["count"], 3)

    def test_refusals_leave_the_scene_untouched(self):
        self.assertEqual(array_ops.set_value("count", 4), (False, array_ops.NEED_ARRAY))
        self.assertEqual(array_ops.remove(), (False, array_ops.NEED_ARRAY))
        self.assertEqual(array_ops.apply(), (False, array_ops.NEED_ARRAY))
        bpy.ops.object.mode_set(mode="EDIT")
        self.assertEqual(array_ops.start("LINEAR"), (False, array_ops.NEED_OBJECT))
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.data.objects.remove(self.obj)
        self.assertEqual(array_ops.start("LINEAR"), (False, array_ops.NEED_MESH))
        self.assertEqual(len(bpy.data.objects), 0)

    def test_the_pivot_is_not_listed_with_the_objects(self):
        array_ops.start("CIRCULAR")
        collection = bpy.context.scene.collection.name
        shown = collection_bridge.view(collection, 0, 20)
        self.assertEqual([r["name"] for r in shown["rows"]], ["A"])
        self.assertEqual(shown["total"], 1)
        self.assertEqual(collection_bridge.listing()[0]["count"], 1)

    def test_deleting_the_object_removes_its_pivot(self):
        array_ops.start("CIRCULAR")
        self.assertTrue(object_ops.object_op("delete"))
        self.assertEqual(list(bpy.data.objects), [])

    def test_a_duplicate_gets_its_own_pivot_when_it_changes(self):
        array_ops.start("CIRCULAR")
        bpy.ops.object.duplicate()
        copy = bpy.context.active_object
        self.assertIsNot(copy, self.obj)
        put(count=5)
        mine, theirs = array_ops.pivot_of(self.obj), array_ops.pivot_of(copy)
        self.assertEqual((mine is not None, theirs is not None, mine is theirs), (True, True, False))
        self.assertEqual(self.obj.modifiers[array_ops.MODIFIER].count, 3)

    def test_the_modifier_list_shows_the_array_and_edits_stay_in_step(self):
        array_ops.start("LINEAR")
        scene = BlenderScene.__new__(BlenderScene)
        scene.setup_modeling()
        listed = scene.modifier_state()
        self.assertEqual([(m["name"], m["type"]) for m in listed], [("VRM Array", "ARRAY")])
        scene.modifier_set("VRM Array", "count", 6)
        self.assertEqual(len(points(self.obj)), 6 * CUBE)

    def test_a_pivot_left_by_a_removed_modifier_is_not_kept_next_to_the_new_one(self):
        array_ops.start("CIRCULAR")
        scene = BlenderScene.__new__(BlenderScene)
        scene.setup_modeling()
        scene.modifier_remove("VRM Array")
        self.assertIsNone(array_ops.state())
        array_ops.start("CIRCULAR")
        self.assertEqual(sorted(o.name for o in bpy.data.objects), ["A", "A Pivot"])
        self.assertIsNotNone(array_ops.pivot_of(self.obj))

    def test_the_scene_marks_the_surface_changed_after_each_array_call(self):
        scene = BlenderScene.__new__(BlenderScene)
        calls = (("array_start", ("LINEAR",), "start"), ("array_set", ("count", 4), "set_value"),
                 ("array_apply", (), "apply"), ("array_remove", (), "remove"))
        for method, args, name in calls:
            with mock.patch("vrmodeler.blender.scene_modeling.changed") as changed, \
                    mock.patch.object(array_ops, name, return_value=(True, None)) as inner:
                self.assertEqual(getattr(scene, method)(*args), (True, None))
            inner.assert_called_once_with(*args)
            changed.assert_called_once_with()
        self.assertEqual(array_spec.MODES[0][0], "LINEAR")


if __name__ == "__main__":
    unittest.main()
