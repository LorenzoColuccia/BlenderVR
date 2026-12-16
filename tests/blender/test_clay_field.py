import unittest
from itertools import product

import bl
import bmesh
import numpy as np
from bl import bpy
from mathutils.bvhtree import BVHTree
from shapekit import sculpt_target

from vrmodeler.blender import clay_carve, clay_field, clay_stamps
from vrmodeler.blender.clay_volume import PAD, TILE, cell_keys

VOXEL = 0.02
FINE = 0.01


def arrays(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", tris)
    return clay_carve.read(mesh).astype(np.float32), tris.reshape(-1, 3)


def lattice(key, voxel=VOXEL):
    origin = np.array(key) * TILE - 1
    grid = np.stack(np.meshgrid(*[np.arange(PAD)] * 3, indexing="ij"), axis=-1).reshape(-1, 3)
    return (grid + origin) * voxel


def ball(points):
    return np.linalg.norm(points, axis=1) - 0.5


def box(points):
    q = np.abs(points) - 0.5
    return np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(q.max(axis=1), 0.0)


def donut(points):
    ring = np.hypot(points[:, 0], points[:, 1]) - 0.35
    return np.hypot(ring, points[:, 2]) - 0.15


def disagreements(tiles):
    out = []
    for key, grid in tiles.items():
        for step in product((-1, 0, 1), repeat=3):
            other = tiles.get(tuple(k + s for k, s in zip(key, step)))
            if other is None or not any(step):
                continue
            a, b = [], []
            for axis in range(3):
                low, high = (TILE, PAD) if step[axis] > 0 else (0, 2) if step[axis] < 0 else (0, PAD)
                shift = 0 if step[axis] == 0 else -step[axis] * TILE
                a.append(slice(low, high))
                b.append(slice(low + shift, high + shift))
            if not np.array_equal(grid[tuple(a)], other[tuple(b)]):
                out.append((key, step))
    return out


class FieldCase(unittest.TestCase):
    def check(self, found, truth, voxel=VOXEL, limit=0.1):
        tiles, inside = found
        worst = 0.0
        for key, grid in tiles.items():
            points = lattice(key, voxel)
            real, got = truth(points) / voxel, grid.reshape(-1)
            near = np.abs(real) < 1.7
            worst = max(worst, float(np.abs(got[near] - real[near]).max(initial=0.0)))
            far = np.abs(real) > 0.2
            self.assertTrue(np.array_equal(np.sign(got[far]), np.sign(real[far])), key)
        self.assertLess(worst, limit)
        self.assertLessEqual(float(max(g.max() for g in tiles.values())), clay_stamps.BAND)
        self.assertGreaterEqual(float(min(g.min() for g in tiles.values())), -clay_stamps.BAND)
        for key in inside:
            self.assertNotIn(key, tiles)
            self.assertLess(float(truth(lattice(key, voxel)).max()), 0.0)
        return inside


class ConvertTests(FieldCase):
    def test_a_sphere_becomes_a_field_that_follows_the_distance_within_a_few_hundredths(self):
        found = clay_field.convert(*arrays(sculpt_target(5)), VOXEL)
        inside = self.check(found, ball)
        self.assertGreater(len(found[0]), 100)
        self.assertGreater(len(inside), 10)

    def test_every_tile_and_its_neighbours_agree_on_the_shared_lattice_points(self):
        tiles, _ = clay_field.convert(*arrays(sculpt_target(5)), VOXEL)
        self.assertEqual(disagreements(tiles), [])

    def test_a_cube_keeps_its_edges_and_flat_sides(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        found = clay_field.convert(*arrays(bpy.context.active_object), VOXEL)
        self.check(found, box, limit=0.05)

    def test_a_ring_keeps_the_hole_outside(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.35, minor_radius=0.15,
                                         major_segments=64, minor_segments=32)
        tiles, inside = clay_field.convert(*arrays(bpy.context.active_object), FINE)
        self.check((tiles, inside), donut, FINE, limit=0.2)
        self.assertNotIn((0, 0, 0), inside)
        self.assertNotIn((0, 0, 0), tiles)
        self.assertGreater(len(inside), 10)

    def test_a_hollow_shell_keeps_the_cavity_outside(self):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5)
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.2)
        bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if all(v.co.length < 0.25 for v in f.verts)])
        bm.verts.ensure_lookup_table()
        world = np.array([v.co[:] for v in bm.verts], dtype=np.float32)
        tris = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int32)
        bm.free()
        tiles, inside = clay_field.convert(world, tris, FINE)
        self.assertNotIn((0, 0, 0), inside)
        self.assertNotIn((0, 0, 0), tiles)
        middle = [np.linalg.norm(lattice(key, FINE)[PAD ** 3 // 2]) for key in inside]
        self.assertGreater(len([r for r in middle if 0.27 < r < 0.43]), 5)
        self.assertFalse([r for r in middle if r < 0.2 or r > 0.5])


class LimitTests(unittest.TestCase):
    def test_a_cell_too_small_for_the_object_is_refused_with_a_reason(self):
        for voxel in (0.003, 0.0005):
            with self.assertRaises(clay_field.Refused) as caught:
                clay_field.convert(*arrays(sculpt_target(5)), voxel)
            self.assertIn("cell size", str(caught.exception))

    def test_a_cube_with_huge_flat_faces_is_sampled_not_missed(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        world, tris = arrays(bpy.context.active_object)
        cells = clay_field.unpack(clay_field.touched(world, tris, VOXEL))
        for plane in (25, -25):
            found = {tuple(cell) for cell in cells[cells[:, 0] == plane][:, 1:].tolist()}
            self.assertLessEqual(set(product(range(-25, 26), repeat=2)), found)

    def test_a_sampling_budget_of_too_many_points_is_refused_before_sampling(self):
        keep, clay_field.MAX_SAMPLES = clay_field.MAX_SAMPLES, 10
        try:
            with self.assertRaises(clay_field.Refused) as caught:
                clay_field.touched(*arrays(sculpt_target(4)), VOXEL)
        finally:
            clay_field.MAX_SAMPLES = keep
        self.assertIn("too coarse", str(caught.exception))

    def test_many_scattered_cells_are_refused_by_the_point_budget(self):
        spots = np.zeros((6000, 3), dtype=np.int64)
        spots[:, 0] = np.arange(6000) * 10
        with self.assertRaises(clay_field.Refused):
            clay_field.grown(cell_keys(spots))

    def test_walls_far_apart_are_refused_before_looking_for_cavities(self):
        tree = BVHTree.FromPolygons([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)], [(0, 1, 2)])
        with self.assertRaises(clay_field.Refused):
            clay_field.interior(tree, np.array([[0, 0, 0], [100, 100, 100]]), VOXEL)

    def test_the_tile_budget_is_enforced(self):
        keep, clay_field.MAX_TILES = clay_field.MAX_TILES, 10
        try:
            with self.assertRaises(clay_field.Refused):
                clay_field.convert(*arrays(sculpt_target(5)), VOXEL)
        finally:
            clay_field.MAX_TILES = keep


if __name__ == "__main__":
    bl.register()
    unittest.main()
