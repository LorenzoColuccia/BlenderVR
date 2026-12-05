import unittest
from unittest import mock

import bl
import bmesh
from bl import bpy
from shapekit import counts, sculpt_target, stamp, undoable

from vrmodeler.blender import shape_ops, surface
from vrmodeler.blender.scene import BlenderScene


class ShapeRefusalTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()

    def tearDown(self):
        shape_ops.sweep()

    def test_refusals_leave_the_mesh_alone_and_cost_no_undo_step(self):
        shape = stamp("sphere", (0.5, 0.0, 0.0))
        start = counts(self.obj)
        self.assertEqual(shape_ops.apply(stamp("sphere", (4.0, 0.0, 0.0)), "subtract"),
                         (False, "Nothing to subtract here", 0))
        self.assertEqual(shape_ops.apply({"vertices": [], "faces": []}, "add"),
                         (False, "Shape failed", 0))
        self.assertEqual(shape_ops.apply(shape, "mix"), (False, "Shape failed", 0))
        with mock.patch.object(shape_ops, "MAX_FACES", 10):
            self.assertEqual(shape_ops.apply(shape, "add"),
                             (False, "Too many faces for a Shape", 0))
        self.obj.shape_key_add(name="Basis")
        self.assertEqual(shape_ops.apply(shape, "add"), (False, "Shape keys are not supported", 0))
        self.assertEqual(counts(self.obj), start)

    def test_a_mesh_shared_with_another_object_is_refused(self):
        twin = bpy.data.objects.new("Twin", self.obj.data)
        bpy.context.scene.collection.objects.link(twin)
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                         (False, "Mesh is shared with another object", 0))
        self.obj.data.use_fake_user = True
        bpy.data.objects.remove(twin)
        self.assertTrue(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add")[0])

    def test_an_open_mesh_is_refused_and_a_loose_edge_does_not_matter(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        plane = bpy.context.active_object
        self.assertEqual(shape_ops.open_edges(plane.data), 4)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        bm = bmesh.new()
        bm.from_mesh(self.obj.data)
        bm.edges.new((bm.verts.new((3.0, 0.0, 0.0)), bm.verts.new((3.0, 1.0, 0.0))))
        bm.to_mesh(self.obj.data)
        bm.free()
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertEqual(bpy.context.view_layer.objects.active, plane)
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                         (False, "Mesh is not closed", 0))

    def test_outside_sculpt_mode_nothing_is_done(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                         (False, "Shape needs Sculpt Mode", 0))

    def test_sweep_removes_only_unlinked_leftovers(self):
        bpy.data.objects.new(shape_ops.PREFIX, bpy.data.meshes.new(shape_ops.PREFIX))
        bpy.data.meshes.new(shape_ops.PREFIX)
        mine = bpy.data.objects.new(shape_ops.PREFIX + "_mine", bpy.data.meshes.new("keep"))
        bpy.context.scene.collection.objects.link(mine)
        shape_ops.sweep()
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay", shape_ops.PREFIX + "_mine"})
        self.assertEqual([m.name for m in bpy.data.meshes if m.name.startswith(shape_ops.PREFIX)], [])
        self.assertIn("keep", {m.name for m in bpy.data.meshes})

    def test_a_shape_that_changes_nothing_is_reported_but_still_counts_as_a_step(self):
        inside = stamp("sphere", (0.0, 0.0, 0.0), 0.05)
        start = counts(self.obj)
        self.assertEqual(shape_ops.apply(inside, "add"), (False, "No change (inside or bad mesh)", 1))
        self.assertEqual(counts(self.obj), start)
        self.assertEqual(shape_ops.apply(inside, "subtract"), (True, None, 1))
        self.assertGreater(counts(self.obj)[1], start[1])

    def test_a_flipped_face_makes_the_solver_leave_the_mesh_alone(self):
        bm = bmesh.new()
        bm.from_mesh(self.obj.data)
        bm.faces.ensure_lookup_table()
        bm.faces[10].normal_flip()
        bm.to_mesh(self.obj.data)
        bm.free()
        start = counts(self.obj)
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                         (False, "No change (inside or bad mesh)", 1))
        self.assertEqual(counts(self.obj), start)
        self.assertEqual(list(self.obj.modifiers), [])

    def test_the_scene_wrapper_applies_marks_the_surface_and_sweeps_on_close(self):
        scene = BlenderScene()
        version = surface.STATE["version"]
        self.assertEqual(scene.shape_apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"), (True, None, 1))
        self.assertGreater(surface.STATE["version"], version)
        bpy.data.objects.new(shape_ops.PREFIX, bpy.data.meshes.new(shape_ops.PREFIX))
        scene.close()
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay"})


class ShapeUndoTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()

    def tearDown(self):
        shape_ops.sweep()

    def test_undo_and_redo_follow_the_shape_and_the_helper_never_stays(self):
        start = counts(self.obj)
        with mock.patch.object(shape_ops.mask_ops, "run", undoable):
            self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                             (True, None, 1))
        grown = counts(bpy.data.objects["Clay"])
        self.assertNotEqual(grown, start)
        bpy.ops.ed.undo()
        self.assertEqual(counts(bpy.data.objects["Clay"]), start)
        bpy.ops.ed.redo()
        self.assertEqual(counts(bpy.data.objects["Clay"]), grown)
        shape_ops.sweep()
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay"})
        self.assertEqual([m.name for m in bpy.data.meshes if m.name.startswith(shape_ops.PREFIX)], [])
        with mock.patch.object(shape_ops.mask_ops, "run", undoable):
            self.assertTrue(shape_ops.apply(stamp("cube", (0.0, 0.5, 0.0)), "subtract")[0])
        self.assertEqual(bpy.data.objects["Clay"].mode, "SCULPT")


if __name__ == "__main__":
    bl.register()
    unittest.main()
