import math
import unittest

from bl import bpy
from shapekit import RADIUS, counts, sculpt_target, stamp, volume

from vrmodeler.blender import clay_ops, mask_ops, shape_ops
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import shapes

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)
BALL = 4.0 / 3.0 * math.pi * RADIUS ** 3


class CreateTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def stroke(self, kind="sphere", points=((0.0, 0.0, 1.0), (0.3, 0.0, 1.0))):
        return shapes.build(kind, list(points), RIGHT, UP, RADIUS)

    def test_a_stroke_becomes_a_selected_active_closed_object_in_the_active_collection(self):
        extra = bpy.data.collections.new("Parts")
        bpy.context.scene.collection.children.link(extra)
        bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children["Parts"]
        done, note, _ = clay_ops.create(self.stroke(), RADIUS)
        obj = bpy.context.view_layer.objects.active
        self.assertEqual((done, note), (True, None))
        self.assertEqual((obj.name, obj.type), ("Clay", "MESH"))
        self.assertTrue(obj.select_get())
        self.assertEqual([c.name for c in obj.users_collection], ["Parts"])
        self.assertEqual(shape_ops.open_edges(obj.data), 0)

    def test_the_new_object_has_the_volume_of_the_stroke_with_outward_faces(self):
        clay_ops.create(self.stroke(), RADIUS)
        capsule = math.pi * RADIUS ** 2 * 0.3 + BALL
        self.assertAlmostEqual(volume(bpy.context.active_object) / capsule, 1.0, delta=0.05)

    def test_the_voxel_size_follows_the_brush_radius(self):
        clay_ops.create(self.stroke(), 0.05)
        self.assertAlmostEqual(bpy.context.active_object.data.remesh_voxel_size, 0.01, places=6)
        clay_ops.create(self.stroke(), 1e-5)
        self.assertAlmostEqual(bpy.context.active_object.data.remesh_voxel_size, clay_ops.VOXEL_FLOOR)

    def test_a_cube_stroke_keeps_its_flat_faces_and_a_ball_is_smooth(self):
        clay_ops.create(self.stroke("cube"), RADIUS)
        self.assertFalse(any(p.use_smooth for p in bpy.context.active_object.data.polygons))
        clay_ops.create(self.stroke("sphere"), RADIUS)
        self.assertTrue(all(p.use_smooth for p in bpy.context.active_object.data.polygons))

    def test_a_second_clay_does_not_replace_the_first_and_only_the_new_one_is_selected(self):
        clay_ops.create(self.stroke(), RADIUS)
        first = bpy.context.active_object
        clay_ops.create(self.stroke(), RADIUS)
        self.assertEqual(len([o for o in bpy.data.objects if o.name.startswith("Clay")]), 2)
        self.assertFalse(first.select_get())
        self.assertIsNot(bpy.context.active_object, first)

    def test_an_empty_stroke_is_refused_and_leaves_no_object(self):
        self.assertEqual(clay_ops.create({"vertices": [], "faces": []}, RADIUS), (False, "Clay failed", 0))
        self.assertEqual(len(bpy.data.objects), 0)


class RemeshTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03

    def tearDown(self):
        shape_ops.sweep()

    def test_after_a_stroke_the_surface_is_remeshed_at_the_voxel_size(self):
        self.assertTrue(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add")[0])
        before = volume(self.obj)
        done, note = clay_ops.remesh()
        self.assertEqual((done, note), (True, None))
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertAlmostEqual(volume(self.obj) / before, 1.0, delta=0.08)
        edges = [(self.obj.data.vertices[e.vertices[0]].co - self.obj.data.vertices[e.vertices[1]].co).length
                 for e in self.obj.data.edges]
        self.assertLess(max(edges), 3.0 * 0.03)

    def test_a_voxel_much_coarser_than_the_mesh_leaves_the_detail_alone(self):
        self.obj.data.remesh_voxel_size = 0.3
        before = counts(self.obj)
        done, note = clay_ops.remesh()
        self.assertFalse(done)
        self.assertEqual(note, "Not kept uniform: the voxel is much coarser than the mesh")
        self.assertEqual(counts(self.obj), before)

    def test_a_voxel_that_would_make_millions_of_faces_is_skipped_with_the_reason(self):
        self.obj.data.remesh_voxel_size = 0.0007
        before = counts(self.obj)
        done, note = clay_ops.remesh()
        self.assertFalse(done)
        self.assertTrue(note.startswith("Not kept uniform: Voxel too small"), note)
        self.assertEqual(counts(self.obj), before)

    def test_nothing_to_remesh_outside_sculpt_mode(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertEqual(clay_ops.remesh(), (False, None))

    def test_the_default_limit_is_below_the_general_remesh_limit(self):
        self.assertLess(clay_ops.FACE_LIMIT, mask_ops.MAX_FACES)


class SceneTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def test_creating_clay_enters_sculpt_mode_on_the_new_object(self):
        scene = BlenderScene()
        shape = shapes.build("sphere", [(0.0, 0.0, 1.0)], RIGHT, UP, RADIUS)
        done, note, _ = scene.clay_create(shape, RADIUS, False)
        self.assertEqual((done, note), (True, None))
        self.assertEqual(scene.current_mode(), "SCULPT")
        self.assertEqual(scene.sculpt_target(), "Clay")


if __name__ == "__main__":
    unittest.main()
