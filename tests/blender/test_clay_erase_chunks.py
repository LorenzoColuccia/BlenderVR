import unittest
from itertools import pairwise
from unittest import mock

import bl
from shapekit import sculpt_target, volume
from test_clay_session import ClaySessionBase

from vrmodeler.blender import mask_ops, shape_ops
from vrmodeler.core import clay_flow

DIG = [(0.0, -0.15), (0.0, -0.05), (0.0, 0.05), (0.0, 0.15), (0.0, 0.25)]


class ChunkedEraseTests(ClaySessionBase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03
        patch = mock.patch.object(shape_ops, "carvable", return_value=False)
        patch.start()
        self.addCleanup(patch.stop)
        self.start()
        self.session.tool_state.uniform = False
        self.session.tool_state.sign = "subtract"
        for name in ("INTERVAL", "LOAD"):
            patch = mock.patch.object(clay_flow, name, 0.0)
            patch.start()
            self.addCleanup(patch.stop)

    def test_the_erasing_goes_on_while_the_trigger_is_still_held(self):
        sizes = []
        self.frame(*DIG[0], False)
        for x, z in DIG:
            self.frame(x, z, True)
            sizes.append(volume(self.obj))
        self.assertGreater(self.session.shape.stroke["flow"].applied, 2)
        self.assertTrue(all(b < a for a, b in pairwise(sizes)), sizes)
        self.frame(*DIG[-1], False)
        self.assertEqual(self.session.errors, 0)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)

    def test_the_chunks_do_not_push_undo_steps_but_the_close_does_once(self):
        with mock.patch("vrmodeler.blender.steps.push", return_value=True) as push, \
                mock.patch.object(mask_ops, "run", wraps=mask_ops.run) as run:
            self.draw(DIG)
        self.assertEqual(push.call_count, 1)
        calls = [c for c in run.call_args_list if c.args and c.args[0].idname_py() == "object.modifier_apply"]
        self.assertGreater(len(calls), 3)
        self.assertTrue(all(c.args[1] is False for c in calls))
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))

    def test_a_refusal_in_the_middle_stops_the_flow_and_keeps_what_was_laid(self):
        real = shape_ops.apply
        count = []

        def refuse(shape, sign, undo=True):
            count.append(1)
            if len(count) >= 3:
                return False, "Mesh is not closed", 0
            return real(shape, sign, undo)

        with mock.patch.object(shape_ops, "apply", refuse):
            self.draw(DIG)
        self.assertEqual(len(count), 3)
        self.assertEqual(self.session.tool_state.note, "Mesh is not closed")
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)


if __name__ == "__main__":
    bl.register()
    unittest.main()
