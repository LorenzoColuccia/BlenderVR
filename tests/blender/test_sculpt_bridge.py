import unittest
from unittest import mock

import bl
from bl import bpy
from vrmodeler.blender import runtime, sculpt_bridge
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.blender.sculpt_bridge import UNDO_STEPS
from vrmodeler.blender.sources import SimSource
from vrmodeler.core import mathx
from vrmodeler.core.toolstate import BRUSH


class SculptBridgeTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        bl.register()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube

    def tearDown(self):
        bl.unregister()

    def test_target_follows_sculpt_mode(self):
        scene = BlenderScene()
        self.assertIsNone(scene.sculpt_target())
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertEqual(scene.sculpt_target(), "Box")
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_hit_distance_on_the_sculpt_object(self):
        scene = BlenderScene()
        self.assertIsNone(scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
        bpy.ops.object.mode_set(mode="SCULPT")
        distance, normal = scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        self.assertAlmostEqual(distance, 2.5, places=5)
        self.assertAlmostEqual(normal[1], -1.0, places=5)
        self.assertIsNone(scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        bpy.ops.object.mode_set(mode="OBJECT")

    def grow_front(self):
        for vertex in self.cube.data.vertices:
            if vertex.co.y < 0.0:
                vertex.co.y = -1.5

    def test_hit_finds_a_protrusion_when_the_evaluated_mesh_is_stale(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        scene = BlenderScene()
        stale = mock.Mock(return_value=None)
        with mock.patch.object(sculpt_bridge, "evaluated_cast", stale):
            self.assertAlmostEqual(scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))[0], 2.5,
                                   places=5)
            self.grow_front()
            scene.sculpt_dab([(0.0, 1.5, 0.0)], 1.0, 0.05, (0.0, 0.0, 0.0))
            distance, normal = scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        self.assertAlmostEqual(distance, 1.5, places=5)
        self.assertAlmostEqual(normal[1], -1.0, places=5)
        stale.assert_not_called()
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_the_aim_follows_the_mesh_only_when_the_stroke_is_over(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        scene = BlenderScene()
        scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        scene.sculpt_begin()
        self.grow_front()
        scene.sculpt_dab([(0.0, 1.5, 0.0)], 1.0, 0.05, (0.0, 0.0, 0.0))
        self.assertAlmostEqual(scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))[0], 2.5,
                               places=5)
        scene.sculpt_end()
        self.assertAlmostEqual(scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))[0], 1.5,
                               places=5)
        scene.close()
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_objects_with_viewport_modifiers_keep_using_the_evaluated_mesh(self):
        self.cube.modifiers.new("Smooth", "SUBSURF")
        bpy.ops.object.mode_set(mode="SCULPT")
        scene = BlenderScene()
        with mock.patch.object(sculpt_bridge, "evaluated_cast",
                               wraps=sculpt_bridge.evaluated_cast) as cast:
            self.assertIsNotNone(scene.sculpt_hit((0.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
        cast.assert_called_once()
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_scene_reports_the_undo_capacity_blender_has_now(self):
        prefs = bpy.context.preferences.edit
        saved = prefs.undo_steps
        prefs.undo_steps = 40
        try:
            self.assertEqual(BlenderScene().undo_capacity(), 40)
        finally:
            prefs.undo_steps = saved

    def test_without_a_window_dabs_fail_safely_and_settings_come_back(self):
        prefs = bpy.context.preferences.edit
        prefs.undo_steps = 32
        bpy.ops.object.mode_set(mode="SCULPT")
        scene = BlenderScene()
        scene.sculpt_begin()
        self.assertEqual(prefs.undo_steps, UNDO_STEPS)
        self.assertFalse(scene.sculpt_dab([(0.0, 3.0, 0.5)], 1.0, 0.05, (0.0, 0.0, 0.0)))
        scene.sculpt_end()
        scene.close()
        self.assertEqual(prefs.undo_steps, 32)
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_sim_session_in_sculpt_mode_counts_failed_dabs(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        source = SimSource()
        current = runtime.start(source, record=False)
        current.session.tool_state.choose(BRUSH)
        head = (mathx.ORIGIN, mathx.IDENTITY_Q)
        source.sim.depth = 2.2
        source.sim.point(head, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        source.sim.set_button("trigger", True)
        current.tick()
        source.sim.set_button("trigger", False)
        current.tick()
        runtime.stop("done")
        self.assertEqual(current.session.errors, 0)
        self.assertEqual(current.session.sculpt.total_failed, 1)
        self.assertIsNone(current.session.undo_log.last())
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_brush_kind_gap_and_no_blender_undo_in_sculpt_mode(self):
        scene = BlenderScene()
        self.assertAlmostEqual(scene.gap("Box", (0.0, 3.0, 1.5)), 1.0, places=5)
        self.assertEqual(scene.gap("Missing", (0.0, 0.0, 0.0)), float("inf"))
        bpy.ops.object.mode_set(mode="SCULPT")
        self.assertEqual(scene.sculpt_brush(), "DRAW")
        self.assertFalse(scene.undo_push("VR Move"))
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_vr_undo_restores_a_sculpt_mode_move(self):
        bpy.ops.object.mode_set(mode="SCULPT")
        current = runtime.start(SimSource(), record=False)
        before = [["Box", [0.0, 3.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]]
        after = [["Box", [1.0, 3.0, 0.0], [1.0, 0.0, 0.0, 0.0], [2.0, 2.0, 2.0]]]
        current.scene.set_transform("Box", *after[0][1:])
        current.session.undo_log.push_transforms(before, after)
        self.assertEqual(bpy.ops.vrmodeler.undo(), {"FINISHED"})
        self.assertEqual(bl.location("Box"), (0.0, 3.0, 0.0))
        self.assertEqual(bpy.ops.vrmodeler.redo(), {"FINISHED"})
        self.assertAlmostEqual(self.cube.matrix_world.to_scale()[0], 2.0, places=5)
        runtime.stop("done")
        self.assertEqual(self.cube.mode, "SCULPT")
        bpy.ops.object.mode_set(mode="OBJECT")

    def test_vr_undo_operators_are_safe_without_history(self):
        self.assertEqual(bpy.ops.vrmodeler.undo(), {"FINISHED"})
        self.assertEqual(bpy.ops.vrmodeler.redo(), {"FINISHED"})


if __name__ == "__main__":
    unittest.main()
