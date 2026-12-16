import unittest

import numpy as np
from bl import bpy
from mathutils import Euler, Vector
from scenes import CUBE, FACES

from vrmodeler.blender import origin_ops
from vrmodeler.blender.navigator import XrNavigator
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import commands, origin_math


def make(name, location=(1.0, 2.0, 3.0), mesh=None):
    if mesh is None:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(CUBE, [], FACES)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = Euler((0.3, 0.4, 0.5))
    obj.scale = (1.0, 2.0, 0.5)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def world_points(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])


class OriginOpsTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def test_the_origin_goes_to_the_point_and_the_geometry_stays_where_it_was(self):
        obj = make("Box")
        before = world_points(obj)
        self.assertTrue(origin_ops.set_origins([("Box", (4.0, -1.0, 0.5))]))
        bpy.context.view_layer.update()
        self.assertTrue(np.allclose(tuple(obj.matrix_world.translation), (4.0, -1.0, 0.5), atol=1e-5))
        self.assertTrue(np.allclose(world_points(obj), before, atol=1e-5))

    def test_rotation_and_scale_are_kept(self):
        obj = make("Box")
        rotation, scale = obj.rotation_euler.copy(), obj.scale.copy()
        origin_ops.set_origins([("Box", (0.0, 0.0, 0.0))])
        bpy.context.view_layer.update()
        self.assertTrue(np.allclose(tuple(obj.rotation_euler), tuple(rotation), atol=1e-5))
        self.assertTrue(np.allclose(tuple(obj.scale), tuple(scale), atol=1e-5))

    def test_children_stay_in_place(self):
        parent, child = make("Parent"), make("Child", (1.0, 2.0, 6.0))
        child.parent = parent
        child.matrix_parent_inverse = parent.matrix_world.inverted()
        bpy.context.view_layer.update()
        before, where = world_points(child), child.matrix_world.copy()
        origin_ops.set_origins([("Parent", (5.0, 5.0, 5.0))])
        bpy.context.view_layer.update()
        self.assertTrue(np.allclose(world_points(child), before, atol=1e-5))
        self.assertTrue(np.allclose(np.array(child.matrix_world), np.array(where), atol=1e-5))

    def test_a_group_all_move_and_the_answer_is_true_if_any_did(self):
        a, b = make("A"), make("B", (3.0, 3.0, 3.0))
        self.assertTrue(origin_ops.set_origins([("A", (0, 0, 0)), ("Missing", (0, 0, 0)), ("B", (0, 0, 0))]))
        bpy.context.view_layer.update()
        self.assertTrue(np.allclose(tuple(a.matrix_world.translation), (0, 0, 0), atol=1e-5))
        self.assertTrue(np.allclose(tuple(b.matrix_world.translation), (0, 0, 0), atol=1e-5))
        self.assertFalse(origin_ops.set_origins([("Missing", (0, 0, 0))]))
        self.assertFalse(origin_ops.set_origins([]))

    def test_a_mesh_shared_by_two_objects_is_left_alone(self):
        first = make("First")
        make("Second", (5.0, 0.0, 0.0), mesh=first.data)
        before = first.matrix_world.copy()
        self.assertFalse(origin_ops.set_origins([("First", (9.0, 9.0, 9.0))]))
        self.assertTrue(np.allclose(np.array(first.matrix_world), np.array(before)))

    def test_shape_keys_empties_and_edit_mode_are_refused(self):
        keyed = make("Keyed")
        keyed.shape_key_add(name="Basis")
        empty = bpy.data.objects.new("Empty", None)
        bpy.context.scene.collection.objects.link(empty)
        editing = make("Editing", (7.0, 0.0, 0.0))
        bpy.context.view_layer.objects.active = editing
        bpy.ops.object.mode_set(mode="EDIT")
        try:
            self.assertFalse(origin_ops.set_origins([("Keyed", (1, 1, 1)), ("Empty", (1, 1, 1)),
                                                     ("Editing", (1, 1, 1))]))
        finally:
            bpy.ops.object.mode_set(mode="OBJECT")

    def test_the_depth_counts_the_parents(self):
        a, b, c = make("A"), make("B"), make("C")
        b.parent, c.parent = a, b
        self.assertEqual([origin_ops.depth(n) for n in ("A", "B", "C", "Missing")], [0, 1, 2, 0])

    def test_to_geometry_puts_the_origin_at_the_middle_of_the_box(self):
        obj = make("Off")
        for vertex in obj.data.vertices:
            vertex.co += Vector((0.0, 0.0, 4.0))
        obj.data.update()
        bpy.context.view_layer.update()
        scene = BlenderScene()
        before = world_points(obj)
        centre = origin_math.bounds_center(scene.box("Off"))
        self.assertTrue(scene.set_origins([("Off", centre)]))
        bpy.context.view_layer.update()
        self.assertTrue(np.allclose(tuple(obj.matrix_world.translation), centre, atol=1e-5))
        self.assertTrue(np.allclose(world_points(obj), before, atol=1e-5))
        local = np.array([tuple(v.co) for v in obj.data.vertices])
        self.assertTrue(np.allclose(local.max(axis=0), -local.min(axis=0), atol=1e-5))
        self.assertEqual(scene.depth("Off"), 0)


class ParentOrderTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.parent = bpy.data.objects.new("P", None)
        self.child = bpy.data.objects.new("C", None)
        for obj in (self.parent, self.child):
            bpy.context.scene.collection.objects.link(obj)
        self.child.location = (0.0, 0.0, 1.0)
        bpy.context.view_layer.update()
        self.child.parent = self.parent
        self.child.matrix_parent_inverse = self.parent.matrix_world.inverted()
        bpy.context.view_layer.update()

    def land(self):
        bpy.context.view_layer.update()
        return (tuple(round(x, 4) for x in self.parent.matrix_world.translation),
                tuple(round(x, 4) for x in self.child.matrix_world.translation))

    def test_writing_the_child_before_the_parent_moves_it_twice(self):
        scene = BlenderScene()
        scene.set_pose("C", ((1.0, 0.0, 1.0), (1.0, 0.0, 0.0, 0.0)))
        scene.set_pose("P", ((1.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0)))
        self.assertEqual(self.land(), ((1.0, 0.0, 0.0), (2.0, 0.0, 1.0)))

    def test_the_commands_write_parents_first_whatever_the_order_given(self):
        turn = (1.0, 0.0, 0.0, 0.0)
        commands.set_poses(BlenderScene(), [("C", (1.0, 0.0, 1.0), turn), ("P", (1.0, 0.0, 0.0), turn)])
        self.assertEqual(self.land(), ((1.0, 0.0, 0.0), (1.0, 0.0, 1.0)))


class BasePoseTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.settings = bpy.context.window_manager.xr_session_settings

    def test_set_base_uses_a_custom_pose_at_scale_one(self):
        self.settings.base_scale = 3.0
        XrNavigator().set_base((0.0, -0.8, 0.5), 0.0)
        self.assertEqual(self.settings.base_pose_type, "CUSTOM")
        self.assertTrue(np.allclose(tuple(self.settings.base_pose_location), (0.0, -0.8, 0.5)))
        self.assertAlmostEqual(self.settings.base_pose_angle, 0.0)
        self.assertEqual(self.settings.base_scale, 1.0)

    def test_restore_brings_back_the_blender_settings_once(self):
        before = (self.settings.base_pose_type, tuple(self.settings.base_pose_location),
                  self.settings.base_pose_angle, self.settings.base_scale)
        navigator = XrNavigator()
        navigator.set_base((1.0, 2.0, 3.0), 0.5)
        navigator.set_base((0.0, -0.8, 0.5), 0.0)
        navigator.restore()
        after = (self.settings.base_pose_type, tuple(self.settings.base_pose_location),
                 self.settings.base_pose_angle, self.settings.base_scale)
        self.assertEqual(after, before)
        self.settings.base_scale = 2.0
        navigator.restore()
        self.assertEqual(self.settings.base_scale, 2.0)


if __name__ == "__main__":
    unittest.main()
