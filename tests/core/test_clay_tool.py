import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import mathx, shortcuts
from vrmodeler.core.quickmode import INVERT
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import SHAPE
from vrmodeler.core.undolog import Entry

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def pen(x, trigger=0.0, stick=(0.0, 0.0)):
    return fakes.hand_at((x, 0.0, 1.0), rot=LEVEL, trigger=trigger, stick=stick)


class ClayBase(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.session = Session(self.scene)
        self.tools = self.session.tool_state
        self.tools.choose(SHAPE)

    def step(self, t, right=None):
        return self.session.step(fakes.frame(t, right=right))

    def stamp(self, t=1):
        self.step(t, pen(0.0))
        self.step(t + 1, pen(0.0, trigger=0.9))
        self.step(t + 2, pen(0.0))

    def ghost(self):
        return self.session.view()["shapes"][0]


class UniformTests(ClayBase):
    def test_a_stroke_is_followed_by_one_remesh_and_both_are_one_undo_entry(self):
        self.stamp()
        self.assertEqual(len(self.scene.shapes), 1)
        self.assertEqual(self.scene.remeshes, 1)
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 2))

    def test_keep_uniform_off_leaves_the_boolean_result_alone(self):
        self.tools.uniform = False
        self.stamp()
        self.assertEqual(self.scene.remeshes, 0)
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_subtracting_is_made_uniform_too(self):
        self.tools.sign = "subtract"
        self.stamp()
        self.assertEqual(self.scene.shapes[0][1], "subtract")
        self.assertEqual(self.scene.remeshes, 1)

    def test_a_refused_stroke_is_not_remeshed(self):
        self.scene.stamp_result = (False, "Mesh is not closed")
        self.stamp()
        self.assertEqual(self.scene.remeshes, 0)
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.tools.note, "Mesh is not closed")

    def test_a_remesh_that_is_skipped_keeps_the_stroke_and_says_why(self):
        self.scene.remesh_result = (False, "Not kept uniform: Voxel too small: about 0.3M faces")
        self.stamp()
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))
        self.assertEqual(self.tools.note, "Not kept uniform: Voxel too small: about 0.3M faces")


class InvertTests(ClayBase):
    def hold(self, pressed=True):
        self.session.quick.hold("left:a", INVERT, pressed)

    def test_the_invert_button_turns_add_into_subtract_and_back(self):
        self.step(0, pen(0.0))
        self.assertEqual(self.ghost()["sign"], "add")
        self.hold()
        self.step(1, pen(0.0))
        self.assertEqual(self.ghost()["sign"], "subtract")
        self.hold(False)
        self.step(2, pen(0.0))
        self.assertEqual(self.ghost()["sign"], "add")

    def test_the_invert_button_also_turns_subtract_into_add(self):
        self.tools.sign = "subtract"
        self.hold()
        self.step(0, pen(0.0))
        self.assertEqual(self.ghost()["sign"], "add")

    def test_a_stroke_keeps_the_sign_it_started_with(self):
        self.step(0, pen(0.0))
        self.hold()
        self.step(1, pen(0.0, trigger=0.9))
        self.hold(False)
        self.step(2, pen(0.0, trigger=0.9))
        self.assertEqual(self.ghost()["sign"], "subtract")
        self.step(3, pen(0.0))
        self.assertEqual(self.scene.shapes[0][1], "subtract")

    def test_the_card_choice_is_untouched_by_the_hold(self):
        self.hold()
        self.stamp()
        self.assertEqual(self.tools.sign, "add")


class InvertButtonTests(ClayBase):
    def left(self, pressed):
        hand = fakes.hand_at((-0.2, 0.0, 1.0))
        hand.a = 1.0 if pressed else 0.0
        return hand

    def test_left_x_is_the_invert_button_out_of_the_box(self):
        self.assertEqual(shortcuts.DEFAULTS["left:a"], INVERT)
        self.assertEqual(self.session.prefs.shortcuts["left:a"], INVERT)

    def test_holding_left_x_switches_the_ghost_to_subtract_until_it_is_released(self):
        self.session.step(fakes.frame(0, right=pen(0.0), left=self.left(False)))
        self.assertEqual(self.ghost()["sign"], "add")
        self.session.step(fakes.frame(1, right=pen(0.0), left=self.left(True)))
        self.session.step(fakes.frame(2, right=pen(0.0), left=self.left(True)))
        self.assertEqual(self.ghost()["sign"], "subtract")
        self.session.step(fakes.frame(3, right=pen(0.0), left=self.left(False)))
        self.session.step(fakes.frame(4, right=pen(0.0), left=self.left(False)))
        self.assertEqual(self.ghost()["sign"], "add")


class ClayCardTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.session.tool_state.choose(SHAPE)

    def test_the_card_has_the_keep_uniform_toggle_and_it_flips_the_state(self):
        self.step()
        self.assertTrue(self.items()["uniform"].on)
        self.assertEqual(self.items()["uniform"].label, "Keep uniform")
        self.click("uniform")
        self.assertFalse(self.session.tool_state.uniform)
        self.step()
        self.assertFalse(self.items()["uniform"].on)

    def test_the_card_has_the_single_toggle_off_by_default_and_it_flips_the_state(self):
        self.step()
        self.assertFalse(self.items()["single"].on)
        self.click("single")
        self.assertTrue(self.session.tool_state.clay_single)
        self.step()
        self.assertTrue(self.items()["single"].on)

    def test_the_card_explains_the_invert_button(self):
        self.step()
        self.assertIn("Invert", self.items()["hint"].label)


if __name__ == "__main__":
    unittest.main()
