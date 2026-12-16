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
    clay_volume,
    shape_ops,
)

VOXEL = 0.02


def world_volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    result = bm.calc_volume(signed=True)
    bm.free()
    return result


class FinishTests(unittest.TestCase):
    def setUp(self):
        clay_object.forget()
        self.obj = bare_target(4)
        self.obj.data.materials.append(bpy.data.materials.new("Paint"))
        self.obj.location = (0.3, -0.2, 0.5)
        self.obj.rotation_euler = (0.2, 0.4, 0.6)
        self.obj.scale = (1.5, 1.0, 0.7)
        bpy.context.view_layer.update()

    def wrapper(self, sign, kind="sphere", radius=0.1):
        display = clay_volume.ClayVolume(kind, radius, RIGHT, UP)
        volume, note = clay_object.attach(display, self.obj, kind, radius, RIGHT, UP, sign, VOXEL)
        self.assertIsNone(note)
        return volume

    def surface_point(self):
        return tuple(self.obj.matrix_world @ self.obj.data.vertices[0].co)

    def test_nothing_changed_means_nothing_is_written(self):
        volume = self.wrapper("add")
        before = clay_carve.read(self.obj.data).copy()
        self.assertEqual(volume.finish(), (False, "No change"))
        self.assertTrue(np.array_equal(clay_carve.read(self.obj.data), before))

    def test_an_added_ball_is_written_back_in_the_objects_own_space_and_keeps_its_material(self):
        before = world_volume(self.obj)
        volume = self.wrapper("add")
        volume.grow(self.surface_point(), RIGHT, UP)
        self.assertEqual(volume.finish(), (True, None))
        self.assertGreater(world_volume(self.obj), before + 0.0005)
        self.assertLess(world_volume(self.obj), before + 0.0045)
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual([m.name for m in self.obj.data.materials], ["Paint"])
        self.assertTrue(np.allclose(tuple(self.obj.location), (0.3, -0.2, 0.5)))
        self.assertTrue(all(p.use_smooth for p in self.obj.data.polygons))
        lengths = np.array([(self.obj.data.vertices[e.vertices[0]].co - self.obj.data.vertices[e.vertices[1]].co).length
                            for e in self.obj.data.edges])
        self.assertLess(lengths.max(), 0.06)

    def test_a_written_surface_is_smooth_and_the_scene_is_told_once(self):
        self.obj.data.shade_flat()
        volume = self.wrapper("add")
        volume.grow(self.surface_point(), RIGHT, UP)
        with mock.patch.object(clay_object, "changed") as signal:
            self.assertEqual(volume.finish(), (True, None))
            self.assertEqual(volume.finish(), (False, "No change"))
        signal.assert_called_once_with()
        self.assertTrue(all(face.use_smooth for face in self.obj.data.polygons))

    def test_a_cut_takes_the_same_volume_in_world_space_and_the_next_stroke_reuses_the_volume(self):
        before = world_volume(self.obj)
        volume = self.wrapper("subtract")
        volume.grow(self.surface_point(), RIGHT, UP)
        volume.finish()
        cut = before - world_volume(self.obj)
        self.assertGreater(cut, 0.0005)
        self.assertLess(cut, 0.0045)
        with mock.patch.object(clay_field, "convert") as convert:
            again = self.wrapper("subtract")
        self.assertEqual(convert.call_count, 0)
        self.assertIs(again.solid, volume.solid)
        self.assertFalse(again.solid.changed)

    def test_two_strokes_in_a_row_leave_the_sum_of_both(self):
        before = world_volume(self.obj)
        for spot in (self.surface_point(), tuple(self.obj.matrix_world @ self.obj.data.vertices[5].co)):
            volume = self.wrapper("add")
            volume.grow(spot, RIGHT, UP)
            self.assertTrue(volume.finish()[0])
        self.assertGreater(world_volume(self.obj), before + 0.002)

    def test_carving_everything_away_keeps_the_mesh_and_forgets_the_volume(self):
        volume = self.wrapper("subtract", radius=0.4)
        volume.solid.half = 20.0
        before = clay_carve.read(self.obj.data).copy()
        for x in np.linspace(-2.0, 2.0, 9):
            for y in np.linspace(-2.0, 2.0, 9):
                for z in np.linspace(-2.0, 2.0, 9):
                    volume.solid.grow((x, y, z), RIGHT, UP)
        self.assertEqual(volume.finish(), (False, "Nothing left to keep"))
        self.assertTrue(np.array_equal(clay_carve.read(self.obj.data), before))
        self.assertEqual(clay_object.CACHE, {})

    def test_a_deleted_object_is_not_a_crash(self):
        volume = self.wrapper("add")
        volume.grow(self.surface_point(), RIGHT, UP)
        bpy.data.objects.remove(self.obj)
        self.assertEqual(volume.finish(), (False, "Nothing left to keep"))


if __name__ == "__main__":
    bl.register()
    unittest.main()
