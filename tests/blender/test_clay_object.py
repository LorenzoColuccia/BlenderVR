import unittest
from unittest import mock

import bl
import bmesh
import numpy as np
from bl import bpy
from shapekit import bare_target
from test_clay_solid import RIGHT, UP

from vrmodeler.blender import (
    clay_carve,
    clay_field,
    clay_object,
    clay_stamps,
    clay_volume,
)

VOXEL = 0.02


def world_volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    result = bm.calc_volume(signed=True)
    bm.free()
    return result


class RefusalTests(unittest.TestCase):
    def setUp(self):
        clay_object.forget()
        self.obj = bare_target(4)

    def test_a_closed_plain_sphere_is_fine(self):
        self.assertIsNone(clay_object.refusal(self.obj))

    def test_uv_maps_colors_and_masks_would_be_lost_so_they_stop_it(self):
        self.obj.data.uv_layers.new(name="UV")
        self.assertIn("UV", clay_object.refusal(self.obj))
        self.obj.data.uv_layers.remove(self.obj.data.uv_layers[0])
        self.assertIsNone(clay_object.refusal(self.obj))
        self.obj.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        self.assertIn("colors", clay_object.refusal(self.obj))

    def test_a_sculpt_mask_or_face_set_stops_it_too(self):
        self.obj.data.attributes.new(".sculpt_mask", "FLOAT", "POINT")
        self.assertIn("masks", clay_object.refusal(self.obj))

    def test_symmetry_and_a_negative_scale_are_not_supported_yet(self):
        self.obj.data.use_mirror_x = True
        self.assertIn("Symmetry", clay_object.refusal(self.obj))
        self.obj.data.use_mirror_x = False
        self.obj.scale = (-1.0, 1.0, 1.0)
        bpy.context.view_layer.update()
        self.assertIn("Negative", clay_object.refusal(self.obj))

    def test_an_open_mesh_or_one_with_shape_keys_goes_the_old_way(self):
        self.obj.shape_key_add(name="Basis")
        self.assertEqual(clay_object.refusal(self.obj), "Shape keys are not supported")
        self.obj.shape_key_clear()
        bm = bmesh.new()
        bm.from_mesh(self.obj.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[0]], context="FACES_ONLY")
        bm.to_mesh(self.obj.data)
        bm.free()
        self.assertEqual(clay_object.refusal(self.obj), "Mesh is not closed")


class AttachTests(unittest.TestCase):
    def setUp(self):
        clay_object.forget()
        self.obj = bare_target(4)
        self.display = clay_volume.ClayVolume("sphere", 0.1, RIGHT, UP)

    def attach(self, radius=0.1, cell=VOXEL):
        return clay_object.attach(self.display, self.obj, "sphere", radius, RIGHT, UP, "add", cell)

    def test_an_eligible_object_gets_a_wrapper_that_still_looks_like_the_display_volume(self):
        volume, note = self.attach()
        self.assertIsNone(note)
        self.assertIsInstance(volume, clay_object.ObjectVolume)
        self.assertIs(volume.display, self.display)
        self.assertTrue(volume.solid)
        self.assertTrue(volume.drawn)
        self.assertIs(volume.shaded.__self__, self.display)
        self.assertEqual((volume.serial, volume.version), (self.display.serial, self.display.version))

    def test_growing_the_wrapper_grows_both_volumes(self):
        volume, _ = self.attach()
        self.assertTrue(volume.grow((0.5, 0.0, 0.0), RIGHT, UP))
        self.assertFalse(self.display.empty())
        self.assertTrue(volume.solid.changed)
        self.assertEqual(volume.solid.half, 5.0)

    def test_the_hand_pose_reaches_the_solid_as_well(self):
        display = clay_volume.ClayVolume("cube", 0.1, RIGHT, UP)
        volume, _ = clay_object.attach(display, self.obj, "cube", 0.1, RIGHT, UP, "add", VOXEL)
        volume.grow((0.5, 0.0, 0.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0))
        self.assertTrue(np.allclose(volume.solid.frame, display.frame))
        self.assertFalse(np.allclose(volume.solid.frame, clay_stamps.frame_of(RIGHT, UP)))

    def test_a_refusal_hands_back_the_display_volume_with_the_reason(self):
        self.obj.data.use_mirror_x = True
        volume, note = self.attach()
        self.assertIs(volume, self.display)
        self.assertEqual(note, "Object volume off: Symmetry is not supported yet")

    def test_a_brush_far_bigger_than_the_cell_and_a_cell_too_small_say_so(self):
        volume, note = self.attach(radius=0.6)
        self.assertIs(volume, self.display)
        self.assertEqual(note, "Object volume off: The brush is too big for this cell size")
        volume, note = self.attach(radius=0.02, cell=0.002)
        self.assertIs(volume, self.display)
        self.assertIn("cell size", note)
        self.assertTrue(note.startswith(clay_object.PREFIX))

    def test_the_converted_object_is_kept_for_the_next_stroke_until_the_mesh_changes(self):
        with mock.patch.object(clay_field, "convert", wraps=clay_field.convert) as convert:
            first, _ = self.attach()
            second, _ = self.attach()
            self.assertIs(first.solid, second.solid)
            self.assertEqual(convert.call_count, 1)
            spots = clay_carve.read(self.obj.data)
            spots[0] += 0.01
            self.obj.data.attributes["position"].data.foreach_set("vector", spots.ravel())
            third, _ = self.attach()
            self.assertIsNot(third.solid, first.solid)
            self.obj.location.x += 0.1
            bpy.context.view_layer.update()
            fourth, _ = self.attach()
            self.assertIsNot(fourth.solid, third.solid)
            fifth, _ = self.attach(cell=0.025)
            self.assertIsNot(fifth.solid, fourth.solid)
            self.assertEqual(convert.call_count, 4)


if __name__ == "__main__":
    bl.register()
    unittest.main()
