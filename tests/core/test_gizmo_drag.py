import math
import unittest

from gizmokit import ABOVE, BOX, HEAD, PIVOT, GizmoCase, Z, near, ring_at

from vrmodeler.core import mathx


class GizmoDragTests(GizmoCase):
    def test_an_arrow_moves_along_its_axis_only_and_is_one_undo_step(self):
        self.drag(near((HEAD, 0.0, 0.0)), near((HEAD + 0.1, 0.0, 0.0)))
        self.assertTrue(mathx.distance(self.scene.get_pose("Blob")[0], (0.1, 1.0, 1.0)) < 1e-6)
        self.assertEqual(self.session.tool_state.xform_note, "Move 10.0 cm")
        self.assertEqual(self.gizmo()["drag"], ("move", 0))
        self.point(near((HEAD + 0.1, 0.0, 0.0)))
        self.assertTrue(mathx.distance(self.scene.get_pose("Blob")[0], (0.1, 1.0, 1.0)) < 1e-6)
        self.assertEqual(self.session.gizmo.done, 1)
        self.assertEqual(self.scene.undo_steps.count("VR Move"), 1)
        self.assertIsNone(self.gizmo()["drag"])

    def test_an_arrow_follows_where_the_ray_passes_closest_to_its_axis(self):
        self.point(near((HEAD, 0.0, 0.0)), eye=(HEAD, -0.5, 1.3))
        self.point(near((HEAD, 0.0, 0.0)), 1.0, eye=(HEAD, -0.5, 1.3))
        self.point(near((0.25, 0.4, 0.3)), 1.0, eye=(0.25, -0.5, 1.3))
        self.assertEqual(self.scene.get_pose("Blob")[0][1:], PIVOT[1:])
        self.assertAlmostEqual(self.scene.get_pose("Blob")[0][0], 0.25 - HEAD, places=5)

    def test_the_rope_goes_to_where_the_ray_meets_the_ring_plane(self):
        self.drag(ring_at(0.7), ring_at(1.4), eye=ABOVE)
        self.assertTrue(mathx.distance(self.gizmo()["hand"], ring_at(1.4)) < 1e-6)
        self.assertEqual(self.gizmo()["drag"], ("rotate", 2))

    def test_a_ring_turns_the_object_about_its_axis_by_the_angle_swept_around_it(self):
        self.drag(ring_at(0.7), ring_at(0.7 + math.pi / 2.0), eye=ABOVE)
        spin = self.scene.get_pose("Blob")[1]
        expected = mathx.q_from_axis_angle(Z, math.pi / 2.0)
        self.assertAlmostEqual(abs(sum(a * b for a, b in zip(spin, expected))), 1.0, places=5)
        self.assertEqual(self.session.tool_state.xform_note, "Rotate 90 deg")

    def test_a_ring_keeps_turning_past_half_a_turn(self):
        self.point(ring_at(0.2), eye=ABOVE)
        self.point(ring_at(0.2), 1.0, eye=ABOVE)
        for degrees in range(30, 301, 30):
            self.point(ring_at(0.2 + math.radians(degrees)), 1.0, eye=ABOVE)
        self.assertEqual(self.session.tool_state.xform_note, "Rotate 300 deg")

    def test_a_ring_seen_edge_on_holds_still_instead_of_jumping(self):
        self.point(ring_at(0.7), eye=(0.1, -0.5, 1.0))
        self.point(ring_at(0.7), 1.0, eye=(0.1, -0.5, 1.0))
        self.point(ring_at(1.2), 1.0, eye=(0.1, -0.5, 1.0))
        self.assertEqual(self.scene.get_pose("Blob")[1], (1.0, 0.0, 0.0, 0.0))

    def test_a_group_turns_around_the_middle_and_keeps_its_shape(self):
        self.scene.selection = ["Blob", "Other"]
        middle = (0.5, 1.0, 1.0)
        self.drag(ring_at(0.7, middle), ring_at(0.7 + math.pi / 2.0, middle), eye=(0.9, 0.4, 2.0))
        a, b = self.scene.get_pose("Blob")[0], self.scene.get_pose("Other")[0]
        self.assertAlmostEqual(mathx.distance(a, b), 1.0, places=5)
        self.assertAlmostEqual(mathx.distance(a, middle), 0.5, places=5)
        self.assertAlmostEqual(a[0], 0.5, places=5)

    def test_a_box_scales_the_axis_and_the_middle_scales_everything(self):
        self.drag(near((BOX, 0.0, 0.0)), near((BOX + 0.2, 0.0, 0.0)))
        scale = self.scene.get_scale("Blob")
        self.assertGreater(scale[0], 1.2)
        self.assertEqual(scale[1:], (1.0, 1.0))
        self.point(near((BOX + 0.2, 0.0, 0.0)))
        self.assertEqual(self.scene.undo_steps.count("VR Transform"), 1)
        self.scene.set_transform("Blob", PIVOT, (1.0, 0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
        self.drag(near((0.0, 0.0, 0.0)), near((0.0, 0.0, 0.0)), near((0.0, 0.0, 0.4)))
        scale = self.scene.get_scale("Blob")
        self.assertEqual(scale[0], scale[1])
        self.assertEqual(scale[1], scale[2])
        self.assertGreater(scale[0], 1.5)

    def test_the_middle_shrinks_when_the_hand_goes_down(self):
        self.drag(near((0.0, 0.0, 0.0)), near((0.0, 0.0, -0.1)))
        self.assertLess(self.scene.get_scale("Blob")[0], 0.6)

    def test_releasing_without_moving_changes_and_commits_nothing(self):
        self.drag(near((HEAD, 0.0, 0.0)), near((HEAD, 0.0, 0.0)))
        self.point(near((HEAD, 0.0, 0.0)))
        self.assertEqual(self.session.gizmo.done, 0)
        self.assertEqual(self.scene.get_pose("Blob")[0], PIVOT)

    def test_undo_during_a_drag_cancels_it(self):
        self.drag(near((HEAD, 0.0, 0.0)), near((HEAD + 0.2, 0.0, 0.0)))
        self.assertEqual(self.session.history("undo"), ("none", None))
        self.assertEqual(self.scene.get_pose("Blob")[0], PIVOT)

    def test_parents_are_written_before_their_children(self):
        self.scene.selection = ["Blob", "Other"]
        self.scene.depths = {"Blob": 1}
        order = []
        original = self.scene.set_transform
        self.scene.set_transform = lambda *args: (order.append(args[0]), original(*args))[1]
        middle = (0.5, 1.0, 1.0)
        self.drag(near((HEAD, 0.0, 0.0), middle), near((HEAD + 0.1, 0.0, 0.0), middle))
        self.assertEqual(order[:2], ["Other", "Blob"])


if __name__ == "__main__":
    unittest.main()
