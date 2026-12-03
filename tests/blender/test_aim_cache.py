import unittest
from unittest import mock

import bl
import bmesh
from bl import bpy

from vrmodeler.blender import aim_cache, surface


class AimMeshTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        self.now = 0.0
        self.aim = aim_cache.AimMesh(clock=lambda: self.now)

    def front(self, stroking=False):
        return self.aim.current(self.cube, stroking).cast((0.0, -3.0, 0.0), (0.0, 1.0, 0.0))

    def stretch(self):
        for vertex in self.cube.data.vertices:
            vertex.co.y *= 2.0

    def test_the_tree_is_built_once_for_the_same_mesh(self):
        with mock.patch.object(self.aim.tree, "build", wraps=self.aim.tree.build) as build:
            first = self.aim.current(self.cube, False)
            second = self.aim.current(self.cube, False)
            self.assertIs(first, second)
            self.assertEqual(build.call_count, 1)
        self.assertAlmostEqual(self.front()[0], 2.5, places=5)

    def test_a_change_is_followed_after_the_stroke_and_not_during_it(self):
        self.assertAlmostEqual(self.front()[0], 2.5, places=5)
        self.stretch()
        surface.mark_changed()
        self.assertAlmostEqual(self.front(True)[0], 2.5, places=5)
        self.assertAlmostEqual(self.front(False)[0], 2.0, places=5)

    def test_silent_edits_are_found_after_the_recheck_period(self):
        self.assertAlmostEqual(self.front()[0], 2.5, places=5)
        self.stretch()
        self.now += aim_cache.RECHECK / 2
        self.assertAlmostEqual(self.front()[0], 2.5, places=5)
        self.now += aim_cache.RECHECK
        self.assertAlmostEqual(self.front()[0], 2.0, places=5)

    def test_an_unchanged_mesh_is_not_fitted_again(self):
        self.front()
        surface.mark_changed()
        with mock.patch.object(self.aim.tree, "fit") as fit:
            self.front()
            self.now += aim_cache.RECHECK * 2
            self.front()
            fit.assert_not_called()

    def test_new_topology_and_another_object_reload_the_tree(self):
        before = len(self.aim.current(self.cube, False).triangles)
        bm = bmesh.new()
        bm.from_mesh(self.cube.data)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
        bm.to_mesh(self.cube.data)
        bm.free()
        self.assertGreater(len(self.aim.current(self.cube, False).triangles), before)
        ball = bpy.data.objects["Ball"]
        found = self.aim.current(ball, False).cast((0.0, -3.0, 0.0), (0.0, 1.0, 0.0))
        self.assertAlmostEqual(found[0], 2.5, delta=0.02)

    def test_objects_that_blender_deforms_after_the_fact_are_left_to_it(self):
        self.assertTrue(aim_cache.usable(self.cube))
        modifier = self.cube.modifiers.new("Smooth", "SUBSURF")
        self.assertFalse(aim_cache.usable(self.cube))
        modifier.show_viewport = False
        self.assertTrue(aim_cache.usable(self.cube))
        self.cube.shape_key_add(name="Basis")
        self.assertFalse(aim_cache.usable(self.cube))

    def test_huge_meshes_use_blender(self):
        with mock.patch.object(aim_cache, "MAX_VERTICES", 4):
            self.assertFalse(aim_cache.usable(self.cube))


if __name__ == "__main__":
    unittest.main()
