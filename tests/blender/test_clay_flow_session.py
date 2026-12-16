import unittest
from itertools import pairwise
from unittest import mock

import bl
import bmesh
from bl import bpy
from shapekit import counts, sculpt_target, volume
from test_clay_session import ClaySessionBase

from vrmodeler.blender import mask_ops, shape_ops
from vrmodeler.core import clay_flow


def islands(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen, count = set(), 0
    for vertex in bm.verts:
        if vertex.index in seen:
            continue
        count += 1
        stack = [vertex]
        while stack:
            item = stack.pop()
            if item.index not in seen:
                seen.add(item.index)
                stack += [edge.other_vert(item) for edge in item.link_edges]
    bm.free()
    return count


PATH = [(0.45, -0.15), (0.45, -0.05), (0.45, 0.05), (0.45, 0.15), (0.45, 0.25)]


class LiveClayTests(ClaySessionBase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03
        self.start()
        self.session.tool_state.uniform = False
        for name in ("INTERVAL", "LOAD"):
            patch = mock.patch.object(clay_flow, name, 0.0)
            patch.start()
            self.addCleanup(patch.stop)

    def test_the_clay_grows_while_the_trigger_is_still_held(self):
        sizes = []
        self.frame(*PATH[0], False)
        for x, z in PATH:
            self.frame(x, z, True)
            sizes.append(volume(self.obj))
        self.assertGreater(self.session.shape.stroke["flow"].applied, 2)
        self.assertTrue(all(b > a for a, b in pairwise(sizes)), sizes)
        self.frame(*PATH[-1], False)
        self.assertEqual(self.session.errors, 0)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)

    def test_the_chunks_join_into_one_continuous_body(self):
        self.draw(PATH)
        self.assertEqual(islands(self.obj), 2)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)

    def test_a_whole_stroke_is_one_undo_entry_however_many_chunks_it_had(self):
        with mock.patch("vrmodeler.blender.steps.push", return_value=True):
            self.draw(PATH)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))

    def test_the_chunks_do_not_push_undo_steps_but_the_close_does_once(self):
        with mock.patch("vrmodeler.blender.steps.push", return_value=True) as push, \
                mock.patch.object(mask_ops, "run", wraps=mask_ops.run) as run:
            self.draw(PATH)
        self.assertEqual(push.call_count, 1)
        calls = [c for c in run.call_args_list if c.args and c.args[0].idname_py() == "object.modifier_apply"]
        self.assertGreater(len(calls), 3)
        self.assertTrue(all(c.args[1] is False for c in calls))

    def test_a_refusal_in_the_middle_stops_the_flow_and_keeps_what_was_laid(self):
        real = shape_ops.apply
        count = []

        def refuse(shape, sign, undo=True):
            count.append(1)
            if len(count) >= 3:
                return False, "Mesh is not closed", 0
            return real(shape, sign, undo)

        with mock.patch.object(shape_ops, "apply", refuse):
            self.draw(PATH)
        self.assertEqual(len(count), 3)
        self.assertEqual(self.session.tool_state.note, "Mesh is not closed")
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)

    def test_single_places_one_stamp_and_nothing_else(self):
        self.session.tool_state.clay_single = True
        start = counts(self.obj)
        before = volume(self.obj)
        self.draw(PATH)
        self.assertEqual(self.session.shape.placed, 1)
        self.assertNotEqual(counts(self.obj), start)
        self.assertLess(volume(self.obj) - before, 4.0 / 3.0 * 3.1416 * 0.05 ** 3 * 1.2)

    def test_the_helper_never_stays(self):
        self.draw(PATH)
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay"})
        self.assertEqual([m.name for m in bpy.data.meshes if m.name.startswith(shape_ops.PREFIX)], [])


if __name__ == "__main__":
    bl.register()
    unittest.main()
