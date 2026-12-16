import math
import unittest

import fakes

from vrmodeler.core import mathx, xform_math, xform_tool
from vrmodeler.core.session import Session

LEVEL = mathx.q_look((0.0, 1.0, 0.0))
FRONT = (0.0, 0.0, 1.0)


class XformToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 1.0, 1.0), radius=0.3)
        self.scene.add("Other", (1.0, 1.0, 1.0), radius=0.3)
        self.scene.selection = ["Blob"]
        self.session = Session(self.scene)
        self.session.tool_state.xform = "move"
        self.t = 0
        self.notes = []

    def hand(self, loc=FRONT, trigger=0.0, rot=LEVEL):
        return fakes.hand_at(loc, rot=rot, trigger=trigger)

    def step(self, loc=FRONT, trigger=0.0, rot=LEVEL):
        self.t += 1
        self.session.step(fakes.frame(self.t, right=self.hand(loc, trigger, rot)))
        return self.session.view()["xforms"]

    def drag(self, *path, rot=LEVEL):
        self.step(path[0], 0.0, rot)
        self.step(path[0], 1.0, rot)
        for loc in path[1:]:
            self.step(loc, 1.0, rot)

    def release(self, loc):
        return self.step(loc, 0.0)

    def test_the_gizmo_sits_on_the_selected_object_with_the_chosen_mode_and_axis(self):
        found = self.step()
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]["mode"], found[0]["axis"], found[0]["active"]), ("move", "free", False))
        self.assertEqual(found[0]["pivot"], (0.0, 1.0, 1.0))
        self.assertEqual(found[0]["length"], xform_tool.GIZMO)

    def test_there_is_no_gizmo_without_a_choice_a_selection_or_in_another_mode(self):
        self.session.tool_state.xform = None
        self.assertEqual(self.step(), [])
        self.session.tool_state.xform = "move"
        self.scene.selection = []
        self.assertEqual(self.step(), [])
        self.scene.selection = ["Blob"]
        self.scene.sculpt_object = "Blob"
        self.assertEqual(self.step(), [])

    def test_a_free_move_follows_the_hand_and_is_one_undo_step_on_release(self):
        self.drag(FRONT, (0.0, 0.0, 1.0))
        self.step((0.2, 0.1, 1.3), 1.0)
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.2, 1.1, 1.3))
        self.assertEqual(self.session.tool_state.xform_note, "Move 37.4 cm")
        self.release((0.2, 0.1, 1.3))
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.2, 1.1, 1.3))
        self.assertEqual(self.session.xform.done, 1)

    def test_a_locked_move_keeps_the_other_axes_still(self):
        self.session.tool_state.xform_axis = "z"
        self.drag(FRONT, (0.5, 0.5, 1.4))
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.4))

    def test_releasing_without_moving_changes_and_commits_nothing(self):
        self.drag(FRONT, FRONT)
        self.release(FRONT)
        self.assertEqual(self.session.xform.done, 0)
        self.assertEqual(self.scene.get_pose("Blob"), ((0.0, 1.0, 1.0), mathx.IDENTITY_Q))

    def test_a_rotation_turns_the_object_around_its_own_centre_with_one_object(self):
        self.session.tool_state.xform = "rotate"
        turned = mathx.q_mul(mathx.q_from_axis_angle((0, 0, 1), math.radians(40)), LEVEL)
        self.drag(FRONT, FRONT)
        self.step(FRONT, 1.0, turned)
        self.assertEqual(self.session.tool_state.xform_note, "Rotate 40 deg")
        self.release(FRONT)
        loc, rot = self.scene.get_pose("Blob")
        self.assertEqual(loc, (0.0, 1.0, 1.0))
        self.assertAlmostEqual(xform_math.angle_of(rot), 40.0, places=4)

    def test_rotating_two_objects_turns_the_group_around_its_centre(self):
        self.session.tool_state.xform = "rotate"
        self.scene.selection = ["Blob", "Other"]
        turned = mathx.q_mul(mathx.q_from_axis_angle((0, 0, 1), math.pi), LEVEL)
        self.drag(FRONT, FRONT)
        self.step(FRONT, 1.0, turned)
        self.release(FRONT)
        for got, want in zip(self.scene.get_pose("Blob")[0], (1.0, 1.0, 1.0)):
            self.assertAlmostEqual(got, want, places=5)
        for got, want in zip(self.scene.get_pose("Other")[0], (0.0, 1.0, 1.0)):
            self.assertAlmostEqual(got, want, places=5)

    def test_scaling_grows_when_the_hand_moves_away_and_shrinks_when_it_comes_closer(self):
        self.session.tool_state.xform = "scale"
        self.drag(FRONT, FRONT)
        self.step((0.0, -1.0, 1.0), 1.0)
        self.assertEqual(self.session.tool_state.xform_note, "Scale x2.00")
        self.step((0.0, 0.5, 1.0), 1.0)
        self.assertEqual(self.session.tool_state.xform_note, "Scale x0.50")
        self.release((0.0, 0.5, 1.0))
        self.assertEqual(self.scene.get_scale("Blob"), (0.5, 0.5, 0.5))
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.0))
        self.assertEqual(self.session.xform.done, 1)

    def test_a_locked_scale_changes_one_axis_only(self):
        self.session.tool_state.xform = "scale"
        self.session.tool_state.xform_axis = "x"
        self.scene.selection = ["Other"]
        self.drag((2.0, 1.0, 1.0), (2.0, 1.0, 1.0))
        self.step((3.0, 1.0, 1.0), 1.0)
        self.release((3.0, 1.0, 1.0))
        scale = self.scene.get_scale("Other")
        self.assertGreater(scale[0], 1.0)
        self.assertEqual(scale[1:], (1.0, 1.0))

    def test_pointing_at_another_object_selects_it_first(self):
        self.scene.selection = ["Blob"]
        self.step((1.0, 0.0, 1.0))
        self.step((1.0, 0.0, 1.0), 1.0)
        self.assertEqual(self.scene.selected(), ["Other"])
        self.step((1.0, 0.0, 1.4), 1.0)
        self.release((1.0, 0.0, 1.4))
        self.assertEqual(self.scene.get_pose("Other")[0][2], 1.4)
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.0))

    def test_with_nothing_selected_or_pointed_at_the_note_says_so(self):
        self.scene.selection = []
        self.step((5.0, 0.0, 5.0))
        self.step((5.0, 0.0, 5.0), 1.0)
        self.assertEqual(self.session.tool_state.xform_note, "Select an object first")
        self.assertEqual(self.session.view()["xforms"], [])

    def test_the_trigger_does_not_grab_while_a_transform_is_chosen(self):
        self.session.tool_state.xform = "rotate"
        self.drag(FRONT, (0.4, 0.0, 1.4))
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.0))
        self.assertEqual(self.session.grab.held, {})

    def test_the_rope_joins_the_pivot_to_the_hand_while_dragging(self):
        self.drag(FRONT, (0.1, 0.0, 1.0))
        found = self.session.view()["xforms"]
        self.assertTrue(found[0]["active"])
        self.assertEqual(found[0]["hand"], (0.1, 0.0, 1.0))
        self.release((0.1, 0.0, 1.0))
        self.assertFalse(self.session.view()["xforms"][0]["active"])

    def test_choosing_another_tool_mid_drag_puts_everything_back(self):
        self.drag(FRONT, (0.3, 0.3, 1.3))
        self.assertNotEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.0))
        self.session.tool_state.xform = None
        self.step((0.3, 0.3, 1.3), 1.0)
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.0))
        self.assertEqual(self.session.xform.done, 0)

    def test_undo_during_a_drag_cancels_it(self):
        self.drag(FRONT, (0.3, 0.3, 1.3))
        self.assertEqual(self.session.history("undo"), ("none", None))
        self.assertEqual(self.scene.get_pose("Blob")[0], (0.0, 1.0, 1.0))


if __name__ == "__main__":
    unittest.main()
