import math
import unittest

import bl
from bl import bpy
from mathutils import Matrix, Vector
from shapekit import BALL, RADIUS, sculpt_target, stamp, volume

from vrmodeler.blender import shape_ops
from vrmodeler.core import shapes

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)


class ShapeOpsTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()

    def tearDown(self):
        shape_ops.sweep()

    def test_a_ball_on_the_surface_adds_about_half_its_volume(self):
        before = volume(self.obj)
        done, note, steps = shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add")
        self.assertEqual((done, note, steps), (True, None, 1))
        gained = (volume(self.obj) - before) / BALL
        self.assertTrue(0.4 < gained < 0.6, gained)

    def test_a_ball_on_the_surface_takes_about_half_its_volume_away(self):
        before = volume(self.obj)
        done, note, steps = shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "subtract")
        self.assertEqual((done, note, steps), (True, None, 1))
        lost = (before - volume(self.obj)) / BALL
        self.assertTrue(0.4 < lost < 0.6, lost)

    def test_a_cube_can_be_added_and_subtracted(self):
        before = volume(self.obj)
        cube = (2.0 * RADIUS) ** 3
        self.assertTrue(shape_ops.apply(stamp("cube", (0.0, 0.0, 0.62)), "add")[0])
        self.assertAlmostEqual((volume(self.obj) - before) / cube, 0.9, delta=0.15)
        mid = volume(self.obj)
        self.assertTrue(shape_ops.apply(stamp("cube", (0.5, 0.0, 0.0)), "subtract")[0])
        self.assertGreater(mid - volume(self.obj), 0.2 * cube)

    def test_a_stroke_away_from_the_object_becomes_a_separate_island(self):
        points = [(1.0, -0.3, 0.0), (1.0, 0.3, 0.0)]
        shape = shapes.build("sphere", points, RIGHT, UP, RADIUS)
        before, verts = volume(self.obj), len(self.obj.data.vertices)
        self.assertTrue(shape_ops.apply(shape, "add")[0])
        capsule = math.pi * RADIUS ** 2 * 0.6 + BALL
        self.assertAlmostEqual((volume(self.obj) - before) / capsule, 1.0, delta=0.05)
        self.assertGreater(len(self.obj.data.vertices), verts)

    def test_a_stroke_cuts_a_groove_along_its_path(self):
        points = [(0.3, -0.4, 0.4), (0.3, 0.4, 0.4)]
        shape = shapes.build("cube", points, RIGHT, UP, 0.05)
        before = volume(self.obj)
        self.assertTrue(shape_ops.apply(shape, "subtract")[0])
        self.assertGreater(before - volume(self.obj), 0.0005)

    def test_the_result_leaves_no_helper_modifier_or_orphan_behind(self):
        meshes, objects = len(bpy.data.meshes), len(bpy.data.objects)
        shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add")
        shape_ops.apply(stamp("cube", (0.0, 0.5, 0.0)), "subtract")
        self.assertEqual((len(bpy.data.meshes), len(bpy.data.objects)), (meshes, objects))
        self.assertEqual(list(self.obj.modifiers), [])
        self.assertEqual((bpy.context.view_layer.objects.active, self.obj.mode),
                         (self.obj, "SCULPT"))

    def test_other_modifiers_stay_in_place_and_are_not_applied(self):
        self.obj.modifiers.new("Keep", "SUBSURF")
        verts = len(self.obj.data.vertices)
        self.assertTrue(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add")[0])
        self.assertEqual([m.name for m in self.obj.modifiers], ["Keep"])
        self.assertLess(abs(len(self.obj.data.vertices) - verts), 2000)

    def test_a_moved_turned_and_scaled_object_is_cut_where_the_shape_is(self):
        self.obj.matrix_world = Matrix.LocRotScale(Vector((1.0, 2.0, 3.0)),
                                                   Vector((0.3, 0.5, 0.7)).to_track_quat("Z", "Y"),
                                                   Vector((2.0, 2.0, 2.0)))
        bpy.context.view_layer.update()
        before = volume(self.obj) * 8.0
        done = shape_ops.apply(stamp("sphere", (1.0 + 1.0, 2.0, 3.0), 0.2), "subtract")
        self.assertEqual(done[0], True)
        ball = 4.0 / 3.0 * math.pi * 0.2 ** 3
        self.assertTrue(0.1 < (before - volume(self.obj) * 8.0) / ball < 1.0)
        far = shape_ops.apply(stamp("sphere", (9.0, 2.0, 3.0), 0.2), "subtract")
        self.assertEqual(far, (False, "Nothing to subtract here", 0))


if __name__ == "__main__":
    bl.register()
    unittest.main()
