import math
import unittest

import fakes
from test_xform_tool import LEVEL

from vrmodeler.core import gizmo_math, mathx, overlay
from vrmodeler.core.session import Session

PIVOT = (0.0, 1.0, 1.0)
SIZE = gizmo_math.LENGTH
HEAD = SIZE * 0.95
BOX = SIZE * gizmo_math.BOX_AT
RING = SIZE * gizmo_math.RING * math.cos(math.pi / 4.0)
Z = (0.0, 0.0, 1.0)


def near(offset, pivot=PIVOT):
    return mathx.add(pivot, offset)


class GizmoToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", PIVOT, radius=0.3)
        self.scene.add("Other", (1.0, 1.0, 1.0), radius=0.3)
        self.scene.selection = ["Blob"]
        self.pulses = []
        self.session = Session(self.scene, haptics=lambda *args: self.pulses.append(args))
        self.session.tool_state.gizmo = True
        self.t = 0

    def step(self, loc, trigger=0.0):
        self.t += 1
        return self.session.step(fakes.frame(self.t, right=fakes.hand_at(loc, rot=LEVEL, trigger=trigger)))

    def drag(self, *path):
        self.step(path[0])
        self.step(path[0], 1.0)
        for loc in path[1:]:
            self.step(loc, 1.0)

    def release(self, loc):
        self.step(loc)

    def gizmo(self):
        found = self.session.view()["gizmos"]
        return found[0] if found else None

    def test_it_shows_at_the_selection_only_while_on_in_object_mode(self):
        self.step(near((1.0, 1.0, 1.0)))
        self.assertEqual(self.gizmo()["pivot"], PIVOT)
        self.session.tool_state.gizmo = False
        self.step(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo())
        self.session.tool_state.gizmo = True
        self.scene.selection = []
        self.step(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo())
        self.scene.selection = ["Blob"]
        self.scene.sculpt_object = "Blob"
        self.step(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo())

    def test_the_pivot_is_the_middle_of_the_selected_origins(self):
        self.scene.selection = ["Blob", "Other"]
        self.step(near((3.0, 3.0, 3.0)))
        self.assertEqual(self.gizmo()["pivot"], (0.5, 1.0, 1.0))

    def test_the_hand_lights_the_handle_it_is_close_to_and_a_pulse_marks_the_change(self):
        self.step(near((HEAD, 0.0, 0.0)))
        self.assertEqual(self.gizmo()["hover"], ("move", 0))
        count = len(self.pulses)
        self.step(near((HEAD, 0.001, 0.0)))
        self.assertEqual(len(self.pulses), count)
        self.step(near((0.0, 0.0, 0.0)))
        self.assertEqual(self.gizmo()["hover"], ("uniform", None))
        self.assertEqual(len(self.pulses), count + 1)
        self.step(near((1.0, 1.0, 1.0)))
        self.assertIsNone(self.gizmo()["hover"])

    def test_an_arrow_moves_along_its_axis_only_and_is_one_undo_step(self):
        self.drag(near((HEAD, 0.0, 0.0)), near((HEAD + 0.1, 0.4, -0.3)))
        self.assertTrue(mathx.distance(self.scene.get_pose("Blob")[0], (0.1, 1.0, 1.0)) < 1e-9)
        self.assertEqual(self.session.tool_state.xform_note, "Move 10.0 cm")
        self.assertEqual(self.gizmo()["drag"], ("move", 0))
        self.release(near((HEAD + 0.1, 0.4, -0.3)))
        self.assertTrue(mathx.distance(self.scene.get_pose("Blob")[0], (0.1, 1.0, 1.0)) < 1e-9)
        self.assertEqual(self.session.gizmo.done, 1)
        self.assertEqual(self.scene.undo_steps.count("VR Move"), 1)
        self.assertIsNone(self.gizmo()["drag"])

    def test_a_ring_turns_the_object_about_its_axis_by_the_angle_swept_around_it(self):
        start = near((RING, RING, 0.0))
        self.drag(start, near((-RING, RING, 0.0)))
        spin = self.scene.get_pose("Blob")[1]
        expected = mathx.q_from_axis_angle(Z, math.pi / 2.0)
        self.assertAlmostEqual(abs(sum(a * b for a, b in zip(spin, expected))), 1.0, places=5)
        self.assertEqual(self.session.tool_state.xform_note, "Rotate 90 deg")

    def test_a_ring_keeps_turning_past_half_a_turn(self):
        reach = SIZE * gizmo_math.RING
        self.step(near((reach * math.cos(0.2), reach * math.sin(0.2), 0.0)))
        self.step(near((reach * math.cos(0.2), reach * math.sin(0.2), 0.0)), 1.0)
        for degrees in range(30, 301, 30):
            angle = 0.2 + math.radians(degrees)
            self.step(near((reach * math.cos(angle), reach * math.sin(angle), 0.0)), 1.0)
        self.assertEqual(self.session.tool_state.xform_note, "Rotate 300 deg")

    def test_a_group_turns_around_the_middle_and_keeps_its_shape(self):
        self.scene.selection = ["Blob", "Other"]
        middle = (0.5, 1.0, 1.0)
        self.drag(near((RING, RING, 0.0), middle), near((-RING, RING, 0.0), middle))
        a, b = self.scene.get_pose("Blob")[0], self.scene.get_pose("Other")[0]
        self.assertAlmostEqual(mathx.distance(a, b), 1.0, places=5)
        self.assertAlmostEqual(mathx.distance(a, middle), 0.5, places=5)
        self.assertAlmostEqual(a[0], 0.5, places=5)

    def test_a_box_scales_the_axis_and_the_middle_scales_everything(self):
        self.drag(near((BOX, 0.0, 0.0)), near((BOX + 0.2, 0.0, 0.0)))
        scale = self.scene.get_scale("Blob")
        self.assertGreater(scale[0], 1.2)
        self.assertEqual(scale[1:], (1.0, 1.0))
        self.release(near((BOX + 0.2, 0.0, 0.0)))
        self.assertEqual(self.scene.undo_steps.count("VR Transform"), 1)
        self.scene.set_transform("Blob", PIVOT, (1.0, 0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
        self.drag(near((0.0, 0.0, 0.0)), near((0.0, 0.0, 0.0)), near((0.0, 0.0, 0.4)))
        scale = self.scene.get_scale("Blob")
        self.assertEqual(scale[0], scale[1])
        self.assertEqual(scale[1], scale[2])
        self.assertNotEqual(scale[0], 1.0)

    def test_the_trigger_away_from_every_handle_goes_on_to_the_other_tools(self):
        self.step(near((2.0, 2.0, 2.0)))
        self.step(near((2.0, 2.0, 2.0)), 1.0)
        self.assertIsNone(self.session.gizmo.drag)
        self.assertEqual(self.scene.selection, [])

    def test_the_trigger_on_a_handle_does_not_reach_the_other_tools(self):
        self.step(near((HEAD, 0.0, 0.0)))
        self.step(near((HEAD, 0.0, 0.0)), 1.0)
        self.step(near((HEAD, 0.0, 0.0)))
        self.assertEqual(self.scene.selection, ["Blob"])

    def test_releasing_without_moving_changes_and_commits_nothing(self):
        self.drag(near((HEAD, 0.0, 0.0)), near((HEAD, 0.0, 0.0)))
        self.release(near((HEAD, 0.0, 0.0)))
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

    def test_the_overlay_draws_it(self):
        self.step(near((HEAD, 0.0, 0.0)))
        view = self.session.view()
        self.assertGreater(len(overlay.segments(view)), len(gizmo_math.HANDLES))


if __name__ == "__main__":
    unittest.main()
