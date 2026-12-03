import types
import unittest
from unittest import mock

import bl
import numpy as np
from bl import bpy

from vrmodeler.blender import lens, lens_select
from vrmodeler.core import lens as rules


def grid(count, step=0.1):
    axis = np.arange(count, dtype=np.float32) * step
    xs, ys = np.meshgrid(axis, axis)
    positions = np.stack([xs.ravel(), ys.ravel(), np.zeros(count * count, np.float32)], axis=1)
    index = np.arange(count * count).reshape(count, count)
    across = np.stack([index[:, :-1].ravel(), index[:, 1:].ravel()], axis=1)
    down = np.stack([index[:-1, :].ravel(), index[1:, :].ravel()], axis=1)
    return positions, np.concatenate([across, down]).astype(np.int32)


def brute(positions, edges, center, reach):
    near = np.linalg.norm(positions - np.asarray(center, np.float32), axis=1) < reach
    return {tuple(edge) for edge in edges if near[edge[0]] or near[edge[1]]}


class PickEdges(unittest.TestCase):
    def test_an_edge_is_picked_when_one_end_is_inside(self):
        positions, edges = grid(21)
        center, reach = (1.0, 1.0, 0.0), 0.25
        picked, covered = lens_select.pick(positions, edges, center, reach, 10000)
        self.assertEqual({tuple(e) for e in picked}, brute(positions, edges, center, reach))
        self.assertEqual(covered, reach)
        self.assertGreater(len(picked), 10)

    def test_the_budget_keeps_the_nearest_edges_and_says_how_far_it_got(self):
        positions, edges = grid(21)
        center = (1.0, 1.0, 0.0)
        picked, covered = lens_select.pick(positions, edges, center, 0.9, 10)
        self.assertEqual(len(picked), 10)
        self.assertLess(covered, 0.9)
        near = np.linalg.norm(positions - np.asarray(center, np.float32), axis=1)
        kept = {tuple(e) for e in picked}
        for edge in edges:
            reach = min(near[edge[0]], near[edge[1]])
            if tuple(edge) not in kept:
                self.assertGreaterEqual(reach, covered - 1e-5)
            else:
                self.assertLessEqual(reach, covered + 1e-5)

    def test_no_edges_or_nothing_near_gives_an_empty_pick(self):
        positions, edges = grid(5)
        picked, covered = lens_select.pick(positions, edges[:0], (0.0, 0.0, 0.0), 1.0, 10)
        self.assertEqual((len(picked), covered), (0, 1.0))
        picked, _ = lens_select.pick(positions, edges, (50.0, 50.0, 50.0), 1.0, 10)
        self.assertEqual(len(picked), 0)


class QuadsOfEdges(unittest.TestCase):
    def test_every_edge_becomes_four_corners_and_two_triangles(self):
        positions = np.array(((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 1)), dtype=np.float32)
        content, indices = lens_select.quads(positions, np.array(((0, 1), (2, 3)), np.int32))
        self.assertEqual(set(content), {"posA", "posB", "corner"})
        self.assertEqual(content["posA"].shape, (8, 3))
        self.assertEqual(content["corner"].shape, (8, 2))
        self.assertEqual(content["posA"].dtype, np.float32)
        self.assertEqual(indices.shape, (4, 3))
        self.assertEqual(indices.dtype, np.int32)
        np.testing.assert_array_equal(content["posA"][:4], np.tile(positions[0], (4, 1)))
        np.testing.assert_array_equal(content["posB"][4:], np.tile(positions[3], (4, 1)))
        np.testing.assert_array_equal(indices, [[0, 1, 2], [2, 1, 3], [4, 5, 6], [6, 5, 7]])
        self.assertEqual({tuple(row) for row in content["corner"][:4].tolist()},
                         {(0.0, -1.0), (0.0, 1.0), (1.0, -1.0), (1.0, 1.0)})

    def test_no_edges_make_empty_arrays(self):
        content, indices = lens_select.quads(np.zeros((3, 3), np.float32), np.zeros((0, 2), np.int32))
        self.assertEqual(len(content["posA"]), 0)
        self.assertEqual(indices.shape, (0, 3))


class ReadTheMesh(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()

    def test_positions_and_edges_match_what_blender_reports(self):
        mesh = bpy.data.objects["Ball"].data
        positions = lens_select.point_positions(mesh)
        edges = lens_select.edge_pairs(mesh)
        self.assertEqual(positions.shape, (len(mesh.vertices), 3))
        self.assertEqual(edges.shape, (len(mesh.edges), 2))
        np.testing.assert_allclose(positions, [tuple(v.co) for v in mesh.vertices], atol=1e-6)
        np.testing.assert_array_equal(edges, [tuple(e.vertices) for e in mesh.edges])

    def test_the_slow_way_gives_the_same_answer_when_the_fast_one_is_missing(self):
        mesh = bpy.data.objects["Box"].data
        stand_in = types.SimpleNamespace(vertices=mesh.vertices, edges=mesh.edges,
                                         attributes=types.SimpleNamespace(get=lambda name: None))
        np.testing.assert_array_equal(lens_select.edge_pairs(stand_in), lens_select.edge_pairs(mesh))
        np.testing.assert_array_equal(lens_select.point_positions(stand_in),
                                      lens_select.point_positions(mesh))

    def test_an_attribute_that_cannot_be_read_falls_back_too(self):
        mesh = bpy.data.objects["Box"].data
        broken = types.SimpleNamespace(domain="EDGE", data=[0] * len(mesh.edges))
        stand_in = types.SimpleNamespace(vertices=mesh.vertices, edges=mesh.edges,
                                         attributes=types.SimpleNamespace(get=lambda name: broken))
        np.testing.assert_array_equal(lens_select.edge_pairs(stand_in), lens_select.edge_pairs(mesh))


class BuildZones(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        self.batches = []
        self.patches = [mock.patch.object(lens, "shader", lambda: "program"),
                        mock.patch.object(lens, "batch_for_shader", self.batch)]
        for patch in self.patches:
            patch.start()

    def tearDown(self):
        for patch in self.patches:
            patch.stop()

    def batch(self, program, kind, content, indices):
        self.batches.append((program, kind, content, indices))
        return "batch"

    def target(self, center, radius, state="ready"):
        return {"side": "right", "center": center, "radius": radius, "state": state}

    def build(self, center, radius):
        return lens.build(self.cube, self.target(center, radius), ("Box", 8, 12), 7, 5.0)

    def test_a_corner_of_the_cube_picks_its_three_edges(self):
        zone = self.build((0.5, 3.5, 0.5), 0.1)
        self.assertEqual(zone["count"], 3)
        self.assertEqual(zone["batch"], "batch")
        program, kind, content, indices = self.batches[0]
        self.assertEqual((program, kind), ("program", "TRIS"))
        self.assertEqual(len(content["posA"]), 12)
        self.assertEqual(indices.shape, (6, 3))
        self.assertAlmostEqual(zone["reach"], 0.1 * rules.MARGIN, places=5)
        self.assertAlmostEqual(zone["effective"], 0.1)
        self.assertEqual((zone["key"], zone["version"], zone["time"]), (("Box", 8, 12), 7, 5.0))
        self.assertEqual(zone["wanted"], 0.1)

    def test_a_big_lens_picks_every_edge(self):
        self.assertEqual(self.build((0.0, 3.0, 0.0), 2.0)["count"], 12)

    def test_nothing_near_means_no_batch(self):
        zone = self.build((30.0, 30.0, 30.0), 0.1)
        self.assertEqual(zone["count"], 0)
        self.assertIsNone(zone["batch"])
        self.assertEqual(self.batches, [])

    def test_the_object_scale_and_position_are_taken_into_account(self):
        self.cube.scale = (2.0, 2.0, 2.0)
        bpy.context.view_layer.update()
        zone = self.build((1.0, 4.0, 1.0), 0.3)
        self.assertEqual(zone["count"], 3)
        self.assertAlmostEqual(zone["reach"], 0.3 * rules.MARGIN, places=5)

    def test_a_flat_object_cannot_have_a_lens(self):
        self.cube.scale = (0.0, 1.0, 1.0)
        bpy.context.view_layer.update()
        zone = self.build((0.0, 3.0, 0.0), 1.0)
        self.assertEqual((zone["count"], zone["batch"]), (0, None))

    def test_too_many_edges_shrink_the_lens_instead_of_the_frame_time(self):
        ball = bpy.data.objects["Ball"]
        with mock.patch.object(rules, "MAX_EDGES", 20):
            zone = lens.build(ball, self.target((4.0, 0.0, 0.5), 0.4), ("Ball", 0, 0), 1, 1.0)
        self.assertEqual(zone["count"], 20)
        self.assertLess(zone["effective"], 0.4)
        self.assertAlmostEqual(zone["effective"], zone["reach"] / rules.MARGIN, places=5)
        self.assertEqual(len(self.batches[-1][2]["posA"]), 80)


if __name__ == "__main__":
    unittest.main()
