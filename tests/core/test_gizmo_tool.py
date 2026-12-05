import unittest

from gizmokit import HEAD, PIVOT, GizmoCase, near

from vrmodeler.core import gizmo_math, overlay


class GizmoToolTests(GizmoCase):
    def test_it_shows_at_the_selection_only_while_on_in_object_mode(self):
        self.point(near((1.0, 1.0, 1.0)))
        self.assertEqual(self.gizmo()["pivot"], PIVOT)
        self.session.tool_state.gizmo = False
        self.point(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo())
        self.session.tool_state.gizmo = "local"
        self.scene.selection = []
        self.point(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo())
        self.scene.selection = ["Blob"]
        self.scene.sculpt_object = "Blob"
        self.point(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo())

    def test_the_pivot_is_the_middle_of_the_selected_origins(self):
        self.scene.selection = ["Blob", "Other"]
        self.point(near((3.0, 3.0, 3.0)))
        self.assertEqual(self.gizmo()["pivot"], (0.5, 1.0, 1.0))

    def test_the_ray_lights_the_handle_it_points_at_and_a_pulse_marks_the_change(self):
        self.point(near((HEAD, 0.0, 0.0)))
        self.assertEqual(self.gizmo()["hover"], ("move", 0))
        count = len(self.pulses)
        self.point(near((HEAD, 0.001, 0.0)))
        self.assertEqual(len(self.pulses), count)
        self.point(near((0.0, 0.0, 0.0)))
        self.assertEqual(self.gizmo()["hover"], ("uniform", None))
        self.assertEqual(len(self.pulses), count + 1)
        self.point(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo()["hover"])

    def test_the_ray_works_from_far_away_not_only_close_by(self):
        self.point(near((HEAD, 0.0, 0.0)), eye=(0.5, -4.0, 1.4))
        self.assertEqual(self.gizmo()["hover"], ("move", 0))

    def test_the_trigger_away_from_every_handle_goes_on_to_the_other_tools(self):
        self.point(near((2.0, 2.0, 2.0)))
        self.point(near((2.0, 2.0, 2.0)), 1.0)
        self.assertIsNone(self.session.gizmo.drag)
        self.assertEqual(self.scene.selection, [])

    def test_the_trigger_on_a_handle_does_not_reach_the_other_tools(self):
        self.point(near((HEAD, 0.0, 0.0)))
        self.point(near((HEAD, 0.0, 0.0)), 1.0)
        self.point(near((HEAD, 0.0, 0.0)))
        self.assertEqual(self.scene.selection, ["Blob"])

    def test_a_handle_hides_the_outline_of_the_object_behind_it_but_only_while_it_is_hovered(self):
        self.point(near((0.0, 0.0, -0.2)))
        self.assertIsNone(self.gizmo()["hover"])
        self.assertEqual(self.session.view()["ray"], {"right": "Blob"})
        self.point(near((HEAD, 0.0, 0.0)))
        self.assertEqual(self.session.view()["ray"], {})
        self.point(near((HEAD, 0.0, 0.0)), 1.0)
        self.point(near((0.0, 0.0, -0.2)), 1.0)
        self.assertEqual(self.session.view()["ray"], {})

    def test_a_ray_on_the_panel_neither_lights_nor_grabs_a_handle(self):
        self.session.menu.covers = lambda side: True
        self.point(near((HEAD, 0.0, 0.0)))
        self.assertIsNone(self.gizmo()["hover"])
        self.point(near((HEAD, 0.0, 0.0)), 1.0)
        self.assertIsNone(self.session.gizmo.drag)

    def test_the_overlay_draws_it(self):
        self.point(near((HEAD, 0.0, 0.0)))
        view = self.session.view()
        self.assertGreater(len(overlay.segments(view)), len(gizmo_math.HANDLES))


if __name__ == "__main__":
    unittest.main()
