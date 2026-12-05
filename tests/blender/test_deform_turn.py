import unittest

import numpy as np
from bl import bpy
from test_deform import TOP, add, points, sphere

from vrmodeler.blender import deform_ops

SPIN = (np.cos(np.pi / 4.0), 0.0, 0.0, np.sin(np.pi / 4.0))


class DeformTurnTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.before = points(self.obj)

    def moved(self):
        return points(self.obj) - self.before

    def around_z(self, vectors):
        return np.degrees(np.arctan2(vectors[:, 1], vectors[:, 0]))

    def test_a_turn_of_the_hand_rotates_the_geometry_about_the_sphere_centre(self):
        deform_ops.begin(TOP, 0.4, 1.0)
        deform_ops.move(TOP, SPIN)
        after = points(self.obj)
        near = np.nonzero(np.linalg.norm(self.before - np.array(TOP), axis=1) < 0.4)[0]
        rel_before, rel_after = self.before[near] - np.array(TOP), after[near] - np.array(TOP)
        self.assertTrue(np.allclose(np.linalg.norm(rel_before, axis=1),
                                    np.linalg.norm(rel_after, axis=1), atol=1e-5))
        wide = near[np.hypot(rel_before[:, 0], rel_before[:, 1]) > 0.05]
        turned = self.around_z(after[wide] - np.array(TOP)) - self.around_z(self.before[wide] - np.array(TOP))
        turned = (turned + 180.0) % 360.0 - 180.0
        self.assertGreater(float(turned.max()), 60.0)
        self.assertLessEqual(float(turned.max()), 90.0 + 1e-3)
        self.assertGreaterEqual(float(turned.min()), -1e-3)
        far = np.linalg.norm(self.before - np.array(TOP), axis=1) >= 0.4
        self.assertFalse(np.any(self.moved()[far]))

    def test_the_turn_fades_out_with_the_same_weights_as_the_move(self):
        deform_ops.begin(TOP, 0.4, 0.5)
        deform_ops.move(TOP, SPIN)
        weights = np.zeros(len(self.before))
        stroke = deform_ops.STATE["stroke"]
        for where, weight, _ in stroke["parts"]:
            weights[stroke["union"][where]] = weight
        after = points(self.obj)
        picked = np.nonzero(np.hypot(self.before[:, 0], self.before[:, 1]) > 0.05)[0]
        picked = picked[weights[picked] > 0.05]
        self.assertGreater(len(picked), 5)
        turned = self.around_z(after[picked] - np.array(TOP)) - self.around_z(self.before[picked] - np.array(TOP))
        turned = (turned + 180.0) % 360.0 - 180.0
        for got, weight in zip(turned, weights[picked]):
            self.assertAlmostEqual(float(got), 90.0 * float(weight), places=2)

    def test_moving_and_turning_together_follow_the_hand_as_a_rigid_grab(self):
        deform_ops.begin(TOP, 0.4, 1.0)
        centre = add(TOP, (0.0, 0.0, 0.3))
        deform_ops.move(centre, SPIN)
        after = points(self.obj)
        pole = int(np.argmax(self.before[:, 2]))
        self.assertTrue(np.allclose(after[pole], centre, atol=1e-5))
        ring = int(np.argmin(np.linalg.norm(self.before - np.array((0.2, 0.0, 0.98)), axis=1)))
        rel = self.before[ring] - np.array(TOP)
        full = deform_ops.STATE["stroke"]["parts"][0][1][np.nonzero(deform_ops.STATE["stroke"]["union"] == ring)[0][0]]
        angle = np.radians(90.0 * float(full))
        rotated = np.array((rel[0] * np.cos(angle) - rel[1] * np.sin(angle),
                            rel[0] * np.sin(angle) + rel[1] * np.cos(angle), rel[2]))
        want = np.array(TOP) + rotated + float(full) * np.array((0.0, 0.0, 0.3))
        self.assertTrue(np.allclose(after[ring], want, atol=1e-4))

    def test_a_turn_without_a_stroke_or_with_no_rotation_does_nothing_extra(self):
        deform_ops.begin(TOP, 0.4, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.2)), (1.0, 0.0, 0.0, 0.0))
        plain = points(self.obj).copy()
        deform_ops.end()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        deform_ops.begin(TOP, 0.4, 1.0)
        deform_ops.move(add(TOP, (0.0, 0.0, 0.2)))
        self.assertTrue(np.allclose(points(self.obj), plain, atol=1e-6))

    def test_symmetry_turns_the_mirrored_side_the_opposite_way(self):
        self.obj.data.use_mirror_x = True
        spot = (0.6, 0.0, 0.8)
        deform_ops.begin(spot, 0.3, 1.0)
        deform_ops.move(spot, SPIN)
        shift = self.moved()
        original = int(np.argmin(np.linalg.norm(self.before - np.array(spot) - np.array((0.0, 0.12, 0.0)), axis=1)))
        mirrored = int(np.argmin(np.linalg.norm(self.before - np.array((-0.6, 0.12, 0.8)), axis=1)))
        self.assertGreater(abs(float(shift[original][0])) + abs(float(shift[original][1])), 0.01)
        self.assertAlmostEqual(float(shift[mirrored][0]), -float(shift[original][0]), places=4)
        self.assertAlmostEqual(float(shift[mirrored][1]), float(shift[original][1]), places=4)
        self.assertAlmostEqual(float(shift[mirrored][2]), float(shift[original][2]), places=4)

    def test_the_turn_is_made_in_the_world_even_when_the_object_is_rotated_and_scaled(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere(location=(1.0, 2.0, 0.0), scale=2.0)
        self.obj.rotation_euler = (0.0, 1.5707963, 0.0)
        bpy.context.view_layer.update()
        before = points(self.obj)
        world = np.array(self.obj.matrix_world)
        start = np.array((1.0, 2.0, 2.0))
        deform_ops.begin(tuple(start), 0.8, 1.0)
        deform_ops.move(tuple(start), SPIN)
        after = points(self.obj)
        near = np.nonzero(np.linalg.norm((before @ world[:3, :3].T + world[:3, 3]) - start, axis=1) < 0.8)[0]
        wb = (before[near] @ world[:3, :3].T + world[:3, 3]) - start
        wa = (after[near] @ world[:3, :3].T + world[:3, 3]) - start
        wide = np.hypot(wb[:, 0], wb[:, 1]) > 0.1
        turned = np.degrees(np.arctan2(wa[wide][:, 1], wa[wide][:, 0]) - np.arctan2(wb[wide][:, 1], wb[wide][:, 0]))
        turned = (turned + 180.0) % 360.0 - 180.0
        self.assertGreater(float(turned.max()), 60.0)
        self.assertTrue(np.allclose(np.linalg.norm(wa, axis=1), np.linalg.norm(wb, axis=1), atol=1e-4))


if __name__ == "__main__":
    unittest.main()
