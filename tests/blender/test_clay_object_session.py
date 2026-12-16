import unittest
from unittest import mock

import bl
import numpy as np
from shapekit import bare_target, sculpt_target, volume
from test_clay_carve_session import DIG
from test_clay_session import ClaySessionBase

from vrmodeler.blender import (
    clay_carve,
    clay_field,
    clay_object,
    clay_ops,
    clay_volume,
    mask_ops,
    shape_ops,
)

ADD = [(0.5, 0.0), (0.5, 0.15)]
CELL = 0.02


class ObjectSession(ClaySessionBase):
    target = staticmethod(bare_target)

    def setUp(self):
        clay_object.forget()
        self.obj = self.target()
        self.obj.data.remesh_voxel_size = 0.03
        self.start()
        tools = self.session.tool_state
        tools.object_volume, tools.volume_cell = True, CELL

    def only_the_volume(self):
        return (mock.patch.object(shape_ops, "apply", side_effect=AssertionError("boolean")),
                mock.patch.object(mask_ops, "voxel_remesh", side_effect=AssertionError("remesh")))


class AddThroughTheVolume(ObjectSession):
    def test_a_stroke_adds_clay_with_no_boolean_and_no_remesh_in_one_undo_entry(self):
        before, boolean, remesh = volume(self.obj), *self.only_the_volume()
        with boolean, remesh, mock.patch("vrmodeler.blender.steps.push", return_value=True) as push:
            self.draw(ADD)
        self.assertEqual(self.session.errors, 0)
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))
        self.assertGreater(volume(self.obj), before)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps, push.call_count), ("shape", 1, 1))
        self.assertEqual({o.name for o in bpy_objects()}, {"Clay"})

    def test_the_surface_it_leaves_is_uniform_at_the_cell_size(self):
        self.draw(ADD)
        mesh = self.obj.data
        lengths = [(mesh.vertices[e.vertices[0]].co - mesh.vertices[e.vertices[1]].co).length for e in mesh.edges]
        self.assertLess(max(lengths), 2.5 * CELL)
        self.assertGreater(float(np.median(lengths)), 0.3 * CELL)

    def test_the_next_stroke_reuses_the_converted_object_and_adds_on_top(self):
        with mock.patch.object(clay_field, "convert", wraps=clay_field.convert) as convert:
            self.draw(ADD)
            first = volume(self.obj)
            self.draw([(0.5, -0.15), (0.5, -0.3)])
        self.assertEqual(convert.call_count, 1)
        self.assertGreater(volume(self.obj), first)
        self.assertEqual(self.session.errors, 0)

    def test_a_change_made_behind_its_back_makes_the_next_stroke_convert_again(self):
        self.draw(ADD)
        spots = clay_carve.read(self.obj.data)
        spots[:, 2] += 0.01
        self.obj.data.attributes["position"].data.foreach_set("vector", spots.ravel())
        with mock.patch.object(clay_field, "convert", wraps=clay_field.convert) as convert:
            self.draw(ADD)
        self.assertEqual(convert.call_count, 1)

    def test_a_long_stroke_that_fills_the_preview_writes_the_object_and_goes_on(self):
        before = volume(self.obj)
        with mock.patch.object(clay_volume, "MAX_TRIS", 300), \
                mock.patch.object(clay_object.ObjectVolume, "finish", autospec=True,
                                  side_effect=clay_object.ObjectVolume.finish) as finish:
            self.draw([(0.5, z) for z in np.linspace(-0.25, 0.25, 12)])
        self.assertGreaterEqual(finish.call_count, 2)
        self.assertGreater(volume(self.obj), before)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual(self.session.errors, 0)


class CarveThroughTheVolume(ObjectSession):
    def setUp(self):
        super().setUp()
        self.session.tool_state.sign = "subtract"

    def test_the_hole_is_shown_while_it_is_dug_and_the_release_writes_the_object_once(self):
        before, boolean, remesh = volume(self.obj), *self.only_the_volume()
        sizes = []
        with boolean, remesh:
            self.frame(*DIG[0], False)
            for x, z in DIG:
                self.frame(x, z, True)
                sizes.append(volume(self.obj))
            self.assertIsInstance(self.session.shape.stroke["volume"], clay_object.ObjectVolume)
            self.assertEqual(self.session.view()["volumes"], [])
            self.frame(*DIG[-1], False)
        self.assertLess(sizes[1], before)
        self.assertEqual(self.session.errors, 0)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertLess(volume(self.obj), before)
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))

    def test_a_cut_then_an_add_then_a_cut_stay_closed_and_convert_once(self):
        with mock.patch.object(clay_field, "convert", wraps=clay_field.convert) as convert:
            self.draw(DIG)
            self.session.tool_state.sign = "add"
            self.draw(DIG[:3])
            self.session.tool_state.sign = "subtract"
            self.draw(DIG[2:])
        self.assertEqual(convert.call_count, 1)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual((self.session.shape.placed, self.session.shape.failed, self.session.errors), (3, 0, 0))

    def test_cancelling_in_the_middle_still_writes_a_closed_object(self):
        self.frame(*DIG[0], False)
        for x, z in DIG[:3]:
            self.frame(x, z, True)
        self.session.shape.cancel()
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual(self.session.errors, 0)


class TheOldWayStaysAvailable(ObjectSession):
    def test_with_the_option_off_the_boolean_and_the_remesh_run_as_before(self):
        self.session.tool_state.object_volume = False
        with mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply, \
                mock.patch.object(clay_ops, "remesh", wraps=clay_ops.remesh) as remesh:
            self.draw(ADD)
        self.assertEqual((apply.call_count, remesh.call_count), (1, 1))
        self.assertEqual(clay_object.CACHE, {})

    def test_without_keep_uniform_the_option_does_nothing(self):
        self.session.tool_state.uniform = False
        with mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply:
            self.draw(ADD)
        self.assertEqual(apply.call_count, 1)
        self.assertEqual(clay_object.CACHE, {})


class AnObjectTheVolumeCannotKeep(ObjectSession):
    target = staticmethod(sculpt_target)

    def test_uv_maps_send_the_stroke_the_old_way_and_the_reason_stays_on_the_panel(self):
        before = volume(self.obj)
        with mock.patch.object(shape_ops, "apply", wraps=shape_ops.apply) as apply:
            self.draw(ADD)
        self.assertEqual(apply.call_count, 1)
        self.assertGreater(volume(self.obj), before)
        self.assertEqual(self.session.tool_state.note, "Object volume off: It would drop UV maps, colors or masks")
        self.assertEqual(self.session.errors, 0)


def bpy_objects():
    from bl import bpy
    return bpy.data.objects


if __name__ == "__main__":
    bl.register()
    unittest.main()
