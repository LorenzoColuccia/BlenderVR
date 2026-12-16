import math
import unittest
from itertools import pairwise
from unittest import mock

import bl
import numpy as np
from bl import bpy
from shapekit import counts, sculpt_target, volume
from test_clay_session import DEPTH, HEAD, ClaySessionBase

from vrmodeler.blender import clay_carve, mask_ops, shape_ops

DIG = [(0.0, -0.15), (0.0, -0.05), (0.0, 0.05), (0.0, 0.15), (0.0, 0.25)]


class LiveCarveTests(ClaySessionBase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03
        self.start()
        self.session.tool_state.uniform = False
        self.session.tool_state.sign = "subtract"

    def turned(self, x, z, up):
        self.source.sim.point(HEAD, (x, DEPTH, z), (0.0, 1.0, 0.0), up)
        self.source.sim.set_button("trigger", True)
        self.assertIsNotNone(self.current.tick())

    def test_the_hole_deepens_at_every_frame_with_no_boolean_before_the_release(self):
        sizes = []
        start, before = counts(self.obj), volume(self.obj)
        self.frame(*DIG[0], False)
        with mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply:
            for x, z in DIG:
                self.frame(x, z, True)
                sizes.append(volume(self.obj))
        self.assertEqual(apply.call_count, 0)
        self.assertEqual(counts(self.obj), start)
        self.assertLess(sizes[0], before)
        self.assertTrue(all(b < a for a, b in pairwise(sizes)), sizes)
        self.assertIsInstance(self.session.shape.stroke["volume"], clay_carve.CarvedVolume)
        self.assertEqual(self.session.view()["volumes"], [])
        self.frame(*DIG[-1], False)
        self.assertEqual(self.session.errors, 0)

    def test_the_release_gives_the_mesh_back_and_lays_one_exact_boolean_in_one_undo_entry(self):
        before = volume(self.obj)
        with mock.patch("vrmodeler.blender.steps.push", return_value=True) as push, \
                mock.patch.object(mask_ops, "run", wraps=mask_ops.run) as run:
            self.draw(DIG)
        calls = [c for c in run.call_args_list if c.args and c.args[0].idname_py() == "object.modifier_apply"]
        self.assertEqual((len(calls), push.call_count), (1, 1))
        self.assertIs(calls[0].args[1], False)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertLess(volume(self.obj), before)
        self.assertEqual(self.session.errors, 0)
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay"})

    def test_the_boolean_works_on_the_original_mesh_not_on_the_preview(self):
        rest = clay_carve.read(self.obj.data)
        seen = []
        real = shape_ops.apply

        def look(shape, sign, undo=True):
            seen.append(clay_carve.read(self.obj.data))
            return real(shape, sign, undo)

        with mock.patch.object(shape_ops, "apply", look):
            self.draw(DIG)
        self.assertEqual(len(seen), 1)
        self.assertTrue(np.array_equal(seen[0], rest))

    def test_what_the_hole_showed_is_close_to_what_the_boolean_leaves(self):
        before = volume(self.obj)
        self.frame(*DIG[0], False)
        for x, z in DIG:
            self.frame(x, z, True)
        shown = before - volume(self.obj)
        self.frame(*DIG[-1], False)
        laid = before - volume(self.obj)
        self.assertGreater(shown, 0.0)
        self.assertAlmostEqual(shown / laid, 1.0, delta=0.5)

    def test_cancelling_the_tool_in_the_middle_leaves_a_clean_closed_mesh(self):
        self.frame(*DIG[0], False)
        for x, z in DIG[:3]:
            self.frame(x, z, True)
        with mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply:
            self.session.shape.cancel()
        self.assertEqual(apply.call_count, 1)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual(self.session.errors, 0)

    def test_a_cube_cutter_takes_the_turn_of_the_controller_while_it_moves(self):
        self.session.tool_state.shape = "cube"
        self.frame(*DIG[0], False)
        self.turned(0.0, -0.15, (0.0, 0.0, 1.0))
        side = self.session.shape.stroke["side"]
        before = self.session.shape.ghost[side]["right"]
        self.turned(0.0, -0.05, (math.sin(0.6), 0.0, math.cos(0.6)))
        after = self.session.shape.ghost[side]["right"]
        volume_ = self.session.shape.stroke["volume"]
        self.assertFalse(np.allclose(before, after, atol=1e-3))
        self.assertTrue(np.allclose(volume_.frame[0], after, atol=1e-4))
        self.assertEqual(self.session.shape.stroke["right"], after)
        self.frame(0.0, -0.05, False)
        self.assertEqual(self.session.errors, 0)


if __name__ == "__main__":
    bl.register()
    unittest.main()
