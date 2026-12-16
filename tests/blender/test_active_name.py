import math
import unittest

import bl
from bl import bpy

from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import gizmo_math, mathx


class ActiveNameTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def test_it_is_the_active_object(self):
        self.assertEqual(self.scene.active_name(), "Box")

    def test_without_an_active_object_it_is_none(self):
        bpy.context.view_layer.objects.active = None
        self.assertIsNone(self.scene.active_name())

    def test_the_pose_rotation_gives_the_local_axes_of_the_object(self):
        self.cube.rotation_euler = (0.0, 0.0, math.pi / 2.0)
        bpy.context.view_layer.update()
        axes = gizmo_math.frame(self.scene.get_pose("Box")[1])
        for found, expected in zip(axes, ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))):
            self.assertLess(mathx.distance(found, expected), 1e-6)
        world = self.cube.matrix_world.to_3x3()
        for index, found in enumerate(axes):
            self.assertLess(mathx.distance(found, tuple(world.col[index].normalized())), 1e-6)


if __name__ == "__main__":
    unittest.main()
