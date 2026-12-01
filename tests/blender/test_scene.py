import math
import unittest

import bl
from bl import bpy
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import mathx


class SceneTests(unittest.TestCase):
    def setUp(self):
        self.cube = bl.reset_scene()
        self.scene = BlenderScene()

    def test_nearest_uses_box_surface(self):
        self.assertEqual(self.scene.nearest((0.0, 2.4, 0.0), 0.12), "Box")
        self.assertIsNone(self.scene.nearest((0.0, 2.0, 0.0), 0.12))
        self.assertEqual(self.scene.nearest((0.0, 3.0, 0.0), 0.0), "Box")

    def test_nearest_respects_rotation(self):
        self.cube.rotation_euler = (0.0, 0.0, math.radians(45.0))
        bpy.context.view_layer.update()
        self.assertEqual(self.scene.nearest((0.0, 2.35, 0.0), 0.05), "Box")
        self.assertIsNone(self.scene.nearest((0.55, 3.55, 0.0), 0.05))

    def test_pick(self):
        self.assertEqual(self.scene.pick((0.0, 0.0, 0.0), (0.0, 1.0, 0.0)), "Box")
        self.assertEqual(self.scene.pick((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)), "Ball")
        self.assertIsNone(self.scene.pick((0.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        self.cube.hide_select = True
        self.assertIsNone(self.scene.pick((0.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
        self.assertIsNone(self.scene.nearest((0.0, 2.5, 0.0), 0.1))

    def test_pose_roundtrip_keeps_scale(self):
        self.cube.scale = (2.0, 1.0, 0.5)
        bpy.context.view_layer.update()
        turn = mathx.q_from_axis_angle((0.0, 0.0, 1.0), 0.7)
        self.scene.set_pose("Box", ((1.0, 2.0, 3.0), turn))
        loc, rot = self.scene.get_pose("Box")
        self.assertTrue(mathx.distance(loc, (1.0, 2.0, 3.0)) < 1e-6)
        self.assertLess(mathx.q_angle(rot, turn), 1e-5)
        scale = tuple(self.cube.matrix_world.to_scale())
        self.assertTrue(mathx.distance(scale, (2.0, 1.0, 0.5)) < 1e-5)

    def test_snapshot_restore_and_select(self):
        snap = self.scene.snapshot()
        self.scene.set_pose("Box", ((9.0, 9.0, 9.0), mathx.IDENTITY_Q))
        missing = self.scene.restore(snap + [{"name": "Gone", "m": snap[0]["m"]}])
        self.assertEqual(missing, ["Gone"])
        self.assertTrue(mathx.distance(bl.location("Box"), (0.0, 3.0, 0.0)) < 1e-6)
        self.scene.select_only("Ball")
        self.assertEqual(bpy.context.view_layer.objects.active.name, "Ball")
        self.assertEqual(self.scene.selected(), ["Ball"])
        self.cube.select_set(True)
        self.assertEqual(sorted(self.scene.selected()), ["Ball", "Box"])
        self.scene.deselect_all()
        self.assertEqual(self.scene.selected(), [])
        self.scene.undo_push("noop")
        self.scene.set_pose("Gone", ((1.0, 1.0, 1.0), mathx.IDENTITY_Q))

    def test_transform_with_scale(self):
        turn = mathx.q_from_axis_angle((0.0, 0.0, 1.0), 0.4)
        self.scene.set_transform("Box", (1.0, 1.0, 1.0), turn, (2.0, 2.0, 2.0))
        self.assertTrue(mathx.distance(self.scene.get_scale("Box"), (2.0, 2.0, 2.0)) < 1e-5)
        self.assertLess(mathx.q_angle(self.scene.get_pose("Box")[1], turn), 1e-5)
        self.scene.set_transform("Gone", (0.0, 0.0, 0.0), mathx.IDENTITY_Q, (1.0, 1.0, 1.0))

    def test_box_corners_in_world(self):
        corners = self.scene.box("Box")
        self.assertEqual(len(corners), 8)
        self.assertTrue(mathx.distance(corners[0], (-0.5, 2.5, -0.5)) < 1e-6)
        self.assertTrue(mathx.distance(corners[6], (0.5, 3.5, 0.5)) < 1e-6)
        self.assertEqual(self.scene.box("Missing"), [])

if __name__ == "__main__":
    unittest.main()
