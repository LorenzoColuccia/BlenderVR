import unittest

import bl
from bl import bpy
from mathutils import Matrix, Vector

from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import mathx, sphere_touch


class SculptTouchTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        bl.register()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def tearDown(self):
        if bpy.context.object is not None and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bl.unregister()

    def test_nothing_is_touched_outside_sculpt_mode(self):
        self.assertIsNone(self.scene.sculpt_touch((0.0, 2.4, 0.0), 0.5))

    def test_the_nearest_point_normal_and_gap_of_the_sphere_over_a_face(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        point, normal, gap = self.scene.sculpt_touch((0.1, 2.4, 0.1), 0.2)
        self.assertTrue(mathx.distance(point, (0.1, 2.5, 0.1)) < 1e-4)
        self.assertAlmostEqual(gap, 0.1, places=4)
        self.assertAlmostEqual(normal[1], -1.0, places=4)

    def test_a_sphere_with_its_centre_inside_the_object_still_finds_the_wall(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        point, normal, gap = self.scene.sculpt_touch((0.0, 2.6, 0.0), 0.3)
        self.assertTrue(mathx.distance(point, (0.0, 2.5, 0.0)) < 1e-4)
        self.assertAlmostEqual(gap, 0.1, places=4)
        self.assertAlmostEqual(normal[1], -1.0, places=4)

    def test_a_sphere_that_does_not_reach_touches_nothing(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertIsNone(self.scene.sculpt_touch((0.0, 2.0, 0.0), 0.3))
        self.assertIsNotNone(self.scene.sculpt_touch((0.0, 2.0, 0.0), 0.55))

    def test_the_footprint_is_the_circle_where_the_sphere_cuts_the_face(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        found = sphere_touch.probe(self.scene, (0.0, 2.4, 0.0), 0.2, 0.003)
        self.assertAlmostEqual(found.footprint, (0.2 ** 2 - 0.1 ** 2) ** 0.5, places=4)
        self.assertTrue(mathx.distance(found.point, (0.0, 2.5, 0.0)) < 1e-4)

    def test_a_moved_rotated_and_scaled_object_is_measured_in_the_world(self):
        self.cube.matrix_world = Matrix.Translation((1.0, 0.0, 0.0)) @ Matrix.Rotation(
            1.5707963, 4, "Z") @ Matrix.Scale(2.0, 4)
        bpy.context.view_layer.update()
        bpy.ops.object.mode_set(mode="SCULPT")
        side = Vector(self.cube.matrix_world @ Vector((0.5, 0.0, 0.0)))
        point, normal, gap = self.scene.sculpt_touch(tuple(side + Vector((0.0, 0.3, 0.0))), 0.5)
        self.assertTrue(mathx.distance(point, tuple(side)) < 1e-3)
        self.assertAlmostEqual(gap, 0.3, places=3)
        self.assertAlmostEqual(normal[1], 1.0, places=3)
        self.assertIsNone(self.scene.sculpt_touch(tuple(side + Vector((0.0, 0.6, 0.0))), 0.5))

    def test_the_normal_stays_a_normal_with_a_stretched_object(self):
        self.cube.matrix_world = Matrix.Scale(1.0, 4) @ Matrix.Diagonal((3.0, 1.0, 1.0, 1.0))
        bpy.context.view_layer.update()
        bpy.ops.object.mode_set(mode="SCULPT")
        point = self.cube.matrix_world @ Vector((0.0, 0.5, 0.0))
        found = self.scene.sculpt_touch(tuple(point + Vector((0.0, 0.1, 0.0))), 0.4)
        self.assertAlmostEqual(found[1][1], 1.0, places=3)
        self.assertAlmostEqual(Vector(found[1]).length, 1.0, places=5)

    def test_an_object_with_a_modifier_is_measured_on_the_evaluated_mesh(self):
        modifier = self.cube.modifiers.new("Push", "DISPLACE")
        modifier.strength = 0.4
        modifier.mid_level = 0.0
        bpy.context.view_layer.update()
        evaluated = self.cube.evaluated_get(bpy.context.evaluated_depsgraph_get())
        low = min((evaluated.matrix_world @ vertex.co).y for vertex in evaluated.data.vertices)
        self.assertGreater(abs(low - 2.5), 0.2)
        bpy.ops.object.mode_set(mode="SCULPT")
        found = self.scene.sculpt_touch((0.0, low - 0.1, 0.0), 0.3)
        self.assertIsNotNone(found)
        self.assertAlmostEqual(found[2], 0.1, places=3)
        self.assertAlmostEqual(found[0][1], low, places=3)

    def test_the_mesh_that_grows_is_followed_once_the_stroke_is_over(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertAlmostEqual(self.scene.sculpt_touch((0.0, 2.3, 0.0), 0.3)[2], 0.2, places=4)
        self.scene.sculpt_begin()
        for vertex in self.cube.data.vertices:
            if vertex.co.y < 0.0:
                vertex.co.y = -1.5
        self.scene.sculpt_dab([(0.0, 1.5, 0.0)], 1.0, 0.05, (0.0, 0.0, 0.0))
        self.assertIsNone(self.scene.sculpt_touch((0.0, 1.4, 0.0), 0.3))
        self.scene.sculpt_end()
        self.assertAlmostEqual(self.scene.sculpt_touch((0.0, 1.4, 0.0), 0.3)[2], 0.1, places=4)
        self.scene.close()


if __name__ == "__main__":
    unittest.main()
