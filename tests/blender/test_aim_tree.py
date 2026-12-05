import random
import unittest

import bl
import bmesh
import numpy as np
from bl import bpy
from mathutils import Vector

from vrmodeler.blender import meshdata
from vrmodeler.blender.aim_tree import CHUNK, AimTree


def sphere(subdivisions):
    mesh = bpy.data.meshes.new("Orb")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Orb", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def random_ray(rng):
    target = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
    origin = target * rng.uniform(0.3, 4.0) + Vector(rng.gauss(0, 0.3) for _ in range(3))
    aim = target * rng.uniform(0.0, 2.0)
    return origin, (aim - origin).normalized()


class AimTreeTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.orb = sphere(4)
        self.positions, self.triangles = meshdata.geometry(self.orb)
        self.tree = AimTree()
        self.tree.build(self.positions, self.triangles)

    def test_the_sphere_is_split_in_many_chunks(self):
        self.assertGreater(len(self.triangles), CHUNK * 8)
        self.assertEqual(len(self.tree.starts), -(-len(self.triangles) // CHUNK))

    def test_it_agrees_with_the_ray_cast_of_blender(self):
        rng = random.Random(7)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        hits = misses = 0
        for _ in range(250):
            origin, direction = random_ray(rng)
            found, location, normal, _ = self.orb.ray_cast(origin, direction, depsgraph=depsgraph)
            mine = self.tree.cast(origin, direction)
            self.assertEqual(mine is not None, found)
            if not found:
                misses += 1
                continue
            hits += 1
            self.assertAlmostEqual(mine[0], (location - origin).length, places=4)
            self.assertGreater(Vector(mine[1]).dot(normal), 0.999)
        self.assertGreater(hits, 80)
        self.assertGreater(misses, 5)

    def test_axis_rays_with_zero_components_hit_and_miss(self):
        distance, normal = self.tree.cast((0.0, -4.0, 0.0), (0.0, 1.0, 0.0))
        self.assertAlmostEqual(distance, 3.0, delta=0.01)
        self.assertAlmostEqual(normal[1], -1.0, delta=0.02)
        self.assertIsNone(self.tree.cast((2.0, -4.0, 0.0), (0.0, 1.0, 0.0)))
        self.assertIsNone(self.tree.cast((0.0, -4.0, 0.0), (0.0, -1.0, 0.0)))

    def test_from_inside_the_far_wall_is_hit_with_an_outward_normal(self):
        distance, normal = self.tree.cast((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
        self.assertAlmostEqual(distance, 1.0, delta=0.01)
        self.assertGreater(normal[0], 0.9)

    def test_refit_follows_vertices_and_a_stale_tree_does_not(self):
        stretched = self.positions.copy()
        stretched[:, 1] *= 2.0
        self.assertAlmostEqual(self.tree.cast((0.0, -4.0, 0.0), (0.0, 1.0, 0.0))[0], 3.0,
                               delta=0.01)
        self.tree.fit(stretched)
        self.assertAlmostEqual(self.tree.cast((0.0, -4.0, 0.0), (0.0, 1.0, 0.0))[0], 2.0,
                               delta=0.02)

    def test_a_new_protrusion_is_hit_only_after_the_refit(self):
        tip = int(np.argmax(self.positions[:, 2]))
        grown = self.positions.copy()
        grown[tip] *= 2.0
        axis = Vector(grown[tip]).normalized()
        origin = axis * 4.0 + Vector((0.02, 0.0, 0.0))
        direction = (Vector(grown[tip]) * 0.9 - origin).normalized()
        old = self.tree.cast(origin, direction)
        self.tree.fit(grown)
        new = self.tree.cast(origin, direction)
        self.assertGreater(old[0] - new[0], 0.5)

    def test_degenerate_triangles_and_empty_meshes_are_safe(self):
        flat = np.array([[0, 0, 0], [0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.float32)
        tree = AimTree()
        tree.build(flat, np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32))
        self.assertIsNone(tree.cast((5.0, 5.0, 5.0), (0.0, 0.0, -1.0)))
        found = tree.cast((0.2, 0.2, 5.0), (0.0, 0.0, -1.0))
        self.assertAlmostEqual(found[0], 5.0, places=5)
        self.assertAlmostEqual(found[1][2], 1.0, places=5)
        empty = AimTree()
        empty.build(flat, np.empty((0, 3), dtype=np.int32))
        self.assertIsNone(empty.cast((0.0, 0.0, 5.0), (0.0, 0.0, -1.0)))
        empty.fit(flat)


if __name__ == "__main__":
    unittest.main()
