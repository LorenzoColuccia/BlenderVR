import math
import types
import unittest
from unittest import mock

import bl
import bmesh
import numpy as np
from bl import bpy
from mathutils import Euler, Vector

from vrmodeler.blender import mask_ops, meshdata, surface
from vrmodeler.blender.scene import BlenderScene


def sphere(radius=0.5):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=64, ring_count=32)
    obj = bpy.context.active_object
    bpy.context.view_layer.update()
    return obj


def remeshed_faces(obj, voxel):
    obj.data.remesh_voxel_size = voxel
    with bpy.context.temp_override(object=obj, active_object=obj):
        bpy.ops.object.voxel_remesh()
    return len(obj.data.polygons)


class ProjectedAreaTests(unittest.TestCase):
    def setUp(self):
        self.cube = bl.reset_scene()

    def area(self, obj):
        return meshdata.projected_area(*meshdata.geometry(obj))

    def test_a_cube_has_its_plain_area_and_a_turned_cube_has_more(self):
        self.assertAlmostEqual(self.area(self.cube), 6.0, places=5)
        bm = bmesh.new()
        bm.from_mesh(self.cube.data)
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), verts=bm.verts,
                         matrix=Euler((0.0, 0.0, math.radians(45.0))).to_matrix())
        bm.to_mesh(self.cube.data)
        bm.free()
        self.assertAlmostEqual(self.area(self.cube), 4.0 * math.sqrt(2.0) + 2.0, places=4)

    def test_a_sphere_counts_one_and_a_half_times_its_area(self):
        self.assertAlmostEqual(self.area(sphere(1.0)) / (4.0 * math.pi), 1.5, delta=0.03)

    def test_no_triangles_no_area(self):
        self.assertEqual(meshdata.projected_area(np.zeros((0, 3), dtype=np.float32),
                                                 np.zeros((0, 3), dtype=np.int32)), 0.0)


class VoxelEstimateTests(unittest.TestCase):
    def setUp(self):
        self.cube = bl.reset_scene()
        mask_ops.forget()

    def tearDown(self):
        mask_ops.forget()

    def test_the_estimate_matches_what_the_remesh_really_makes(self):
        for kind in ("sphere", "monkey"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mask_ops.forget()
            if kind == "sphere":
                obj = sphere()
            else:
                bpy.ops.mesh.primitive_monkey_add(size=1.0)
                obj = bpy.context.active_object
            for voxel in (0.04, 0.02):
                bpy.context.view_layer.update()
                guess = mask_ops.estimate(obj, voxel)
                self.assertAlmostEqual(remeshed_faces(obj, voxel) / guess, 1.0, delta=0.1, msg=kind)
                mask_ops.forget()

    def test_scale_changes_the_estimate_and_the_cached_measure_is_reused(self):
        with mock.patch.object(mask_ops.meshdata, "geometry",
                               wraps=mask_ops.meshdata.geometry) as geometry:
            small = mask_ops.estimate(self.cube, 0.1)
            self.cube.scale = (2.0, 2.0, 2.0)
            bpy.context.view_layer.update()
            self.assertAlmostEqual(mask_ops.estimate(self.cube, 0.1), small * 4.0, places=3)
            self.assertEqual(geometry.call_count, 1)

    def test_changes_are_measured_again_after_a_pause_and_a_new_shape_at_once(self):
        now = [100.0]
        clock = types.SimpleNamespace(monotonic=lambda: now[0])
        with mock.patch.object(mask_ops, "time", clock):
            first = mask_ops.surface_measure(self.cube)
            for vertex in self.cube.data.vertices:
                vertex.co *= 2.0
            surface.mark_changed()
            now[0] += mask_ops.MEASURE_PAUSE / 2
            self.assertEqual(mask_ops.surface_measure(self.cube), first)
            now[0] += mask_ops.MEASURE_PAUSE
            self.assertAlmostEqual(mask_ops.surface_measure(self.cube), first * 4.0, places=3)
            bm = bmesh.new()
            bm.from_mesh(self.cube.data)
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
            bm.to_mesh(self.cube.data)
            bm.free()
            self.assertAlmostEqual(mask_ops.surface_measure(self.cube), first * 4.0, places=3)

    def test_the_grid_follows_position_rotation_and_scale_of_the_object(self):
        self.cube.location = (1.0, 2.0, 3.0)
        self.cube.rotation_euler = (0.0, 0.0, math.radians(90.0))
        self.cube.scale = (1.0, 2.0, 3.0)
        self.cube.data.remesh_voxel_size = 0.1
        bpy.context.view_layer.update()
        grid = mask_ops.voxel_grid(self.cube)
        self.assertEqual([round(Vector(edge).length, 6) for edge in grid["cell"]], [0.1, 0.2, 0.3])
        self.assertAlmostEqual(grid["cell"][0][1], 0.1, places=6)
        self.assertAlmostEqual(grid["cell"][1][0], -0.2, places=6)
        self.assertEqual(tuple(round(v, 6) for v in grid["origin"]), (1.0, 2.0, 3.0))
        self.assertEqual(tuple(round(v, 6) for v in grid["center"]), (1.0, 2.0, 3.0))

    def test_the_scene_gives_the_grid_with_the_state_and_the_faces_on_request(self):
        scene = BlenderScene()
        self.assertNotIn("voxel_grid", scene.panel_state())
        self.assertIsNone(scene.voxel_faces(0.01))
        bpy.context.view_layer.objects.active = self.cube
        bpy.ops.object.mode_set(mode="SCULPT")
        state = scene.panel_state()
        self.assertNotIn("voxel_faces", state)
        self.assertEqual(len(state["voxel_grid"]["cell"]), 3)
        voxel = mask_ops.voxel_size(self.cube)
        self.assertAlmostEqual(scene.voxel_faces(voxel), 6.0 / voxel ** 2, delta=1.0)
        scene.close()
        bpy.ops.object.mode_set(mode="OBJECT")


if __name__ == "__main__":
    unittest.main()
