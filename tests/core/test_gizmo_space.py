import math
import unittest

from gizmokit import BOX, HEAD, PIVOT, GizmoCase, Z, near

from vrmodeler.core import gizmo_math, mathx

TURNED = mathx.q_from_axis_angle(Z, math.pi / 2.0)
EYE = (1.0, 0.9, 1.4)


class GizmoSpaceTests(GizmoCase):
    def turn(self, name="Blob"):
        self.scene.set_transform(name, self.scene.get_pose(name)[0], TURNED, self.scene.get_scale(name))

    def test_local_is_the_default_and_the_axes_follow_the_object_turn(self):
        self.turn()
        self.point(near((2.0, 2.0, 2.0)), eye=EYE)
        axes = self.gizmo()["axes"]
        for found, expected in zip(axes, ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))):
            self.assertTrue(mathx.distance(found, expected) < 1e-9)

    def test_global_ignores_the_turn(self):
        self.turn()
        self.session.tool_state.gizmo = "global"
        self.point(near((2.0, 2.0, 2.0)), eye=EYE)
        self.assertEqual(self.gizmo()["axes"], gizmo_math.AXES)

    def test_the_same_ray_lights_a_different_arrow_in_local_and_in_global(self):
        self.turn()
        self.point(near((0.0, HEAD, 0.0)), eye=EYE)
        self.assertEqual(self.gizmo()["hover"], ("move", 0))
        self.session.tool_state.gizmo = "global"
        self.point(near((0.0, HEAD, 0.0)), eye=EYE)
        self.assertEqual(self.gizmo()["hover"], ("move", 1))

    def test_a_local_arrow_moves_the_object_along_its_own_axis(self):
        self.turn()
        self.drag(near((0.0, HEAD, 0.0)), near((0.0, HEAD + 0.1, 0.0)), eye=EYE)
        self.assertTrue(mathx.distance(self.scene.get_pose("Blob")[0], (0.0, 1.1, 1.0)) < 1e-6)

    def test_the_gizmo_follows_the_object_while_it_is_dragged_and_after(self):
        self.drag(near((HEAD, 0.0, 0.0)), near((HEAD + 0.1, 0.0, 0.0)))
        self.assertTrue(mathx.distance(self.gizmo()["pivot"], (0.1, 1.0, 1.0)) < 1e-6)
        self.point(near((HEAD + 0.1, 0.0, 0.0)))
        self.assertTrue(mathx.distance(self.gizmo()["pivot"], (0.1, 1.0, 1.0)) < 1e-6)

    def test_the_gizmo_turns_with_the_object_while_a_ring_turns_it(self):
        self.drag(near((0.09 * math.cos(0.7), 0.09 * math.sin(0.7), 0.0)),
                  near((0.09 * math.cos(0.7 + math.pi / 2.0), 0.09 * math.sin(0.7 + math.pi / 2.0), 0.0)),
                  eye=(0.1, 0.7, 2.2))
        axes = self.gizmo()["axes"]
        self.assertTrue(mathx.distance(axes[0], (0.0, 1.0, 0.0)) < 1e-6)
        self.assertEqual(self.gizmo()["drag"], ("rotate", 2))

    def test_a_local_box_scales_only_that_local_axis_of_a_turned_object(self):
        self.turn()
        self.drag(near((0.0, BOX, 0.0)), near((0.0, BOX + 0.2, 0.0)), eye=EYE)
        scale = self.scene.get_scale("Blob")
        self.assertGreater(scale[0], 1.2)
        self.assertEqual(scale[1:], (1.0, 1.0))

    def test_a_group_takes_its_axes_from_the_active_object(self):
        self.scene.selection = ["Other", "Blob"]
        self.turn("Other")
        self.point(near((3.0, 3.0, 3.0)), eye=EYE)
        self.assertTrue(mathx.distance(self.gizmo()["axes"][0], (0.0, 1.0, 0.0)) < 1e-9)
        self.scene.selection = ["Blob", "Other"]
        self.point(near((3.0, 3.0, 3.0)), eye=EYE)
        self.assertEqual(self.gizmo()["axes"], gizmo_math.AXES)

    def test_the_overlay_lines_follow_the_axes(self):
        from vrmodeler.core import gizmo_lines
        item = {"pivot": PIVOT, "size": 0.18, "handles": gizmo_math.HANDLES, "hover": None, "drag": None,
                "hand": None, "axes": gizmo_math.frame(TURNED)}
        by_handle = dict(zip(gizmo_math.HANDLES, gizmo_lines.segments(item)))
        tip = by_handle[("move", 0)][1][1]
        self.assertTrue(abs(tip[0] - PIVOT[0]) < 1e-6 and tip[1] > PIVOT[1])


if __name__ == "__main__":
    unittest.main()
