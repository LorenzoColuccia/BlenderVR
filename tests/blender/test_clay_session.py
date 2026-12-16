import unittest
from unittest import mock

import bl
from bl import bpy
from shapekit import counts, sculpt_target, volume

from vrmodeler.blender import runtime, shape_ops
from vrmodeler.blender.sources import SimSource
from vrmodeler.core import mathx, toolstate

HEAD = (mathx.ORIGIN, mathx.IDENTITY_Q)
DEPTH = -1.4


class ClaySessionBase(unittest.TestCase):
    def start(self):
        self.pushes = mock.patch("vrmodeler.blender.steps.push", return_value=True)
        self.pushes.start()
        bl.register()
        self.source = SimSource()
        self.current = runtime.start(self.source, record=False)
        self.session = self.current.session

    def tearDown(self):
        runtime.stop("test done")
        bl.unregister()
        shape_ops.sweep()
        self.pushes.stop()

    def frame(self, x, z, pressed):
        self.source.sim.point(HEAD, (x, DEPTH, z), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        self.source.sim.set_button("trigger", pressed)
        self.assertIsNotNone(self.current.tick())

    def draw(self, path):
        self.frame(*path[0], False)
        for x, z in path:
            self.frame(x, z, True)
        self.frame(*path[-1], False)


class UniformStrokeTests(ClaySessionBase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03
        self.start()

    def test_clay_is_the_tool_the_session_starts_with(self):
        self.frame(0.0, 0.0, False)
        self.assertEqual(self.session.tool_state.tool, toolstate.SHAPE)

    def test_a_stroke_adds_clay_and_leaves_a_uniform_closed_surface_in_one_entry(self):
        before = volume(self.obj)
        self.draw([(0.5, 0.0), (0.5, 0.15)])
        self.assertEqual(self.session.errors, 0)
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))
        self.assertGreater(volume(self.obj), before)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 2))
        self.assertEqual(self.session.history("undo"), ("blender", 2))
        lengths = [(self.obj.data.vertices[e.vertices[0]].co - self.obj.data.vertices[e.vertices[1]].co).length
                   for e in self.obj.data.edges]
        self.assertLess(max(lengths), 0.1)

    def test_with_keep_uniform_off_only_the_boolean_runs(self):
        self.session.tool_state.uniform = False
        self.draw([(0.5, 0.0), (0.5, 0.15)])
        self.assertEqual(self.session.undo_log.last().steps, 1)

    def test_a_voxel_that_would_ruin_the_detail_keeps_the_stroke_and_says_so(self):
        self.obj.data.remesh_voxel_size = 0.5
        start = counts(self.obj)
        self.draw([(0.5, 0.0), (0.5, 0.15)])
        self.assertNotEqual(counts(self.obj), start)
        self.assertEqual(self.session.undo_log.last().steps, 1)
        self.assertIn("coarser", self.session.tool_state.note)

    def test_subtracting_digs_and_stays_uniform(self):
        self.session.tool_state.sign = toolstate.SHAPE_SIGNS[1]
        before = volume(self.obj)
        self.draw([(0.0, 0.0), (0.0, 0.1)])
        self.assertLess(volume(self.obj), before)
        self.assertEqual(self.session.undo_log.last().steps, 2)


class FromNothingTests(ClaySessionBase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.start()
        self.session.tool_state.uniform = False

    def test_without_the_new_clay_button_a_stroke_in_an_empty_scene_does_nothing(self):
        self.draw([(0.0, 0.0), (0.0, 0.2)])
        self.assertEqual(len(bpy.data.objects), 0)

    def test_the_first_stroke_makes_the_object_and_opens_sculpt_mode_with_clay(self):
        self.session.tool_state.clay_new = True
        self.draw([(0.0, 0.0), (0.0, 0.2)])
        self.assertEqual(self.session.errors, 0)
        obj = bpy.data.objects["Clay"]
        self.assertEqual(shape_ops.open_edges(obj.data), 0)
        self.assertGreater(volume(obj), 0.0)
        self.assertEqual(self.current.session.scene.current_mode(), "SCULPT")
        self.frame(0.0, 0.0, False)
        tools = self.session.tool_state
        self.assertEqual((tools.mode, tools.tool, tools.clay_new), ("SCULPT", toolstate.SHAPE, False))
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 3))

    def test_the_next_stroke_adds_to_that_object(self):
        self.session.tool_state.clay_new = True
        self.draw([(0.0, 0.0), (0.0, 0.2)])
        self.frame(0.0, 0.0, False)
        before = volume(bpy.data.objects["Clay"])
        self.draw([(0.15, 0.0), (0.15, 0.2)])
        self.assertGreater(volume(bpy.data.objects["Clay"]), before)
        self.assertEqual(len(bpy.data.objects), 1)


if __name__ == "__main__":
    unittest.main()
