import unittest

import fakes
from fakes_edit import FACE
from vrmodeler.core import mathx
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry

HEAD = ((0.0, 0.0, 1.6), mathx.q_look((0.0, 1.0, 0.0)))


def aiming(loc=(0.2, 1.0, 1.0), trigger=0.0, squeeze=0.0):
    return fakes.hand_at(loc, rot=mathx.q_look((0.0, 1.0, 0.0)), trigger=trigger, squeeze=squeeze)


class EditToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Cube", (0.0, 2.0, 1.0), radius=0.2)
        self.scene.selection = ["Cube"]
        self.scene.edit_object = "Cube"
        self.scene.element = dict(FACE)
        self.session = Session(self.scene)
        self.t = 0

    def step(self, right=None, left=None):
        self.t += 1
        return self.session.step(Frame(t=self.t, head=HEAD, right=right or fakes.Hand(),
                                       left=left or fakes.Hand()))

    def test_select_tap_and_deselect_on_empty_space(self):
        self.step(aiming())
        view = self.session.view()
        self.assertEqual(view["edit_hover"][0]["side"], "right")
        self.assertEqual(view["edit_target"], "Cube")
        self.step(aiming(trigger=1.0))
        self.step(aiming())
        self.assertEqual(self.scene.edit_calls, [("select", 0, False)])
        self.assertEqual(self.session.undo_log.last(), Entry("edit", 1))
        self.scene.element = None
        self.step(aiming(trigger=1.0))
        self.assertEqual(self.scene.edit_calls[-1], ("select_all", "DESELECT"))
        self.assertEqual(self.scene.undo_steps, [])
        self.assertEqual(self.scene.selection, ["Cube"])

    def test_move_drag_sends_world_offsets_and_commits_once(self):
        self.session.tool_state.choose("move")
        self.step(aiming())
        self.step(aiming(trigger=1.0))
        self.step(aiming((0.2, 1.0, 1.1), trigger=1.0))
        self.step(aiming((0.2, 1.0, 1.1)))
        calls = self.scene.edit_calls
        self.assertEqual(calls[0], ("begin", "move", 0, 1))
        self.assertEqual(calls[1][0], "update")
        self.assertLess(mathx.distance(calls[1][1], (0.0, 0.0, 0.1)), 1e-9)
        self.assertEqual(calls[-1], ("end", True, "Move"))
        self.assertEqual(self.session.undo_log.done, [Entry("edit", 1)])
        self.assertEqual(self.session.view()["edit_drag"], None)

    def test_tiny_motion_cancels_and_inset_uses_distance(self):
        self.session.tool_state.choose("extrude")
        self.step(aiming())
        self.step(aiming(trigger=1.0))
        self.step(aiming((0.2, 1.0, 1.001)))
        self.assertEqual(self.scene.edit_calls[-1], ("end", False, "Extrude Region"))
        self.assertEqual(self.session.undo_log.done, [])
        self.session.tool_state.choose("inset")
        self.step(aiming(trigger=1.0))
        self.step(aiming((0.2, 1.03, 1.04), trigger=1.0))
        self.assertAlmostEqual(self.scene.edit_calls[-1][1], 0.05)

    def test_undo_during_a_drag_cancels_it_first(self):
        self.session.tool_state.choose("move")
        self.step(aiming())
        self.step(aiming(trigger=1.0))
        self.assertEqual(self.session.view()["edit_drag"], "move")
        self.assertEqual(self.session.history("undo"), ("none", None))
        self.assertEqual(self.scene.edit_calls[-1], ("end", False, "Cancel"))

    def test_squeeze_grabs_only_the_edited_object(self):
        self.scene.add("Other", (0.3, 1.0, 1.0), radius=0.2)
        self.step(aiming((0.3, 1.0, 1.0), squeeze=1.0))
        self.assertEqual(self.session.grab.held_names(), set())
        self.step(aiming((0.0, 1.85, 1.0)))
        self.step(aiming((0.0, 1.85, 1.0), squeeze=1.0))
        self.assertEqual(self.session.grab.held_names(), {"Cube"})

    def test_inactive_outside_edit_mode(self):
        self.scene.edit_object = None
        self.step(aiming(trigger=1.0))
        self.assertEqual(self.scene.edit_calls, [])
        self.assertEqual(self.session.view()["edit_hover"], [])


if __name__ == "__main__":
    unittest.main()
