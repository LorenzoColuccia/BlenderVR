import unittest
from itertools import pairwise
from unittest import mock

import bl
import bmesh
import numpy as np
from bl import bpy
from shapekit import counts, sculpt_target, volume
from test_clay_session import ClaySessionBase

from vrmodeler.blender import blade_draw, clay_volume, mask_ops, shape_ops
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
DIG = [(0.0, -0.15), (0.0, -0.05), (0.0, 0.05), (0.0, 0.15), (0.0, 0.25)]


class LiveClayTests(ClaySessionBase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03
        self.start()
        self.session.tool_state.uniform = False

    def surface(self):
        volumes = self.session.view()["volumes"]
        return len(volumes[0].surface()[0]) if volumes else 0

    def test_the_clay_grows_on_screen_at_every_frame_while_the_trigger_is_held(self):
        start = counts(self.obj)
        sizes = []
        self.frame(*PATH[0], False)
        for x, z in PATH:
            self.frame(x, z, True)
            sizes.append(self.surface())
        self.assertTrue(all(b > a for a, b in pairwise(sizes)), sizes)
        self.assertEqual(counts(self.obj), start)
        self.frame(*PATH[-1], False)
        self.assertEqual(self.session.errors, 0)

    def test_what_grew_on_screen_is_laid_into_the_mesh_at_the_release_as_one_body(self):
        before = volume(self.obj)
        self.draw(PATH)
        reach = 0.4 + 2.0 * self.session.sculpt.world_radius()
        capsule = 3.1416 * self.session.sculpt.world_radius() ** 2 * reach
        self.assertGreater(volume(self.obj) - before, 0.2 * capsule)
        self.assertEqual(islands(self.obj), 2)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual(self.session.view()["volumes"], [])
        self.assertEqual(self.session.errors, 0)

    def test_a_whole_stroke_is_one_boolean_and_one_undo_entry(self):
        with mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply:
            self.draw(PATH)
        self.assertEqual(apply.call_count, 1)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))

    def test_a_stroke_that_outgrows_one_volume_is_laid_in_parts_as_one_undo_entry(self):
        with mock.patch.object(clay_volume, "MAX_TRIS", 300), \
                mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply:
            self.draw(PATH)
        self.assertGreater(apply.call_count, 1)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("shape", 1))
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual(self.session.errors, 0)

    def test_the_boolean_does_not_push_an_undo_step_but_the_close_does_once(self):
        with mock.patch("vrmodeler.blender.steps.push", return_value=True) as push, \
                mock.patch.object(mask_ops, "run", wraps=mask_ops.run) as run:
            self.draw(PATH)
        self.assertEqual(push.call_count, 1)
        calls = [c for c in run.call_args_list if c.args and c.args[0].idname_py() == "object.modifier_apply"]
        self.assertEqual(len(calls), 1)
        self.assertTrue(all(c.args[1] is False for c in calls))

    def test_the_stroke_is_meshed_within_the_frame_budget_not_all_at_once(self):
        with mock.patch.object(clay_volume, "BUDGET", 0.0):
            self.frame(*PATH[0], False)
            for x, z in PATH:
                self.frame(x, z, True)
            volume_now = self.session.view()["volumes"][0]
            self.assertGreater(len(volume_now.dirty), 0)
            self.frame(*PATH[-1], False)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)

    def test_the_overlay_batch_is_shaded_solid_and_cached_until_the_volume_changes(self):
        self.frame(*PATH[0], False)
        self.frame(*PATH[0], True)
        self.frame(*PATH[1], True)
        view = self.session.view()
        found = blade_draw.batches(view)
        positions, colors, solid, key = found[0]
        self.assertTrue(solid)
        self.assertEqual((len(positions), colors.shape), (len(colors), (len(colors), 4)))
        self.assertTrue(np.all(colors[:, :3] > 0.0) and np.all(colors[:, 3] == 1.0))
        again = blade_draw.batches(view)[0]
        self.assertIs(again[0], positions)
        self.frame(*PATH[2], True)
        self.assertNotEqual(blade_draw.batches(self.session.view())[0][3], key)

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


class LiveEraseTests(ClaySessionBase):
    def setUp(self):
        self.obj = sculpt_target()
        self.obj.data.remesh_voxel_size = 0.03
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
