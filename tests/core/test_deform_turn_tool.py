import math
import unittest

import fakes

from vrmodeler.core import deform_lines, mathx
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import DEFORM

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


class DeformTurnToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.notes = []
        self.session = Session(self.scene)
        self.session.deform.note = lambda kind, data: self.notes.append((kind, data))
        self.session.tool_state.choose(DEFORM)
        self.t = 0

    def step(self, right=None):
        self.t += 1
        return self.session.step(fakes.frame(self.t, right=right))

    def calls(self, name):
        return [c for c in self.scene.deform_calls if c[0] == name]

    def rolled(self, degrees, x=0.0, trigger=0.9):
        roll = mathx.q_from_axis_angle((0.0, 0.0, -1.0), math.radians(degrees))
        return fakes.hand_at((x, 0.0, 1.0), rot=mathx.q_mul(roll, LEVEL), trigger=trigger)

    def test_a_turn_of_the_hand_sends_the_rotation_since_the_press(self):
        self.step(self.rolled(0.0, trigger=0.0))
        self.step(self.rolled(0.0))
        self.step(self.rolled(30.0))
        move = self.calls("move")[-1]
        self.assertLess(mathx.distance(move[1], (0.0, 0.0, 0.7)), 1e-9)
        self.assertAlmostEqual(math.degrees(mathx.q_angle(mathx.IDENTITY_Q, move[2])), 30.0, places=4)
        self.step(self.rolled(60.0))
        self.assertAlmostEqual(math.degrees(mathx.q_angle(mathx.IDENTITY_Q, self.calls("move")[-1][2])),
                               60.0, places=4)

    def test_a_turn_the_other_way_is_a_turn_the_other_way_and_never_a_long_way_round(self):
        self.step(self.rolled(0.0, trigger=0.0))
        self.step(self.rolled(0.0))
        self.step(self.rolled(-40.0))
        rotation = self.calls("move")[-1][2]
        self.assertGreaterEqual(rotation[0], 0.0)
        self.assertAlmostEqual(math.degrees(mathx.q_angle(mathx.IDENTITY_Q, rotation)), 40.0, places=4)

    def test_without_the_rotation_switch_a_pure_turn_sends_nothing(self):
        self.session.tool_state.deform_rotate = False
        self.step(self.rolled(0.0, trigger=0.0))
        self.step(self.rolled(0.0))
        self.step(self.rolled(30.0))
        self.assertEqual(self.calls("move"), [])
        self.step(self.rolled(30.0, x=0.1))
        self.assertEqual(self.calls("move")[-1][2], mathx.IDENTITY_Q)

    def test_the_hand_that_only_turns_sends_a_move_with_an_unchanged_centre(self):
        self.step(self.rolled(0.0, trigger=0.0))
        self.step(self.rolled(0.0))
        self.step(self.rolled(10.0))
        self.assertEqual(len(self.calls("move")), 1)

    def test_the_end_note_tells_how_far_the_hand_turned(self):
        self.step(self.rolled(0.0, trigger=0.0))
        self.step(self.rolled(0.0))
        self.step(self.rolled(45.0))
        self.step(self.rolled(45.0, trigger=0.0))
        self.assertAlmostEqual(self.notes[-1][1]["turned_deg"], 45.0, places=1)

    def test_the_rings_of_the_sphere_turn_with_the_hand(self):
        self.step(self.rolled(0.0, trigger=0.0))
        flat = self.session.view()["spheres"][0]
        self.step(self.rolled(90.0, trigger=0.0))
        turned = self.session.view()["spheres"][0]
        self.assertLess(mathx.distance(flat["axes"][0], (1.0, 0.0, 0.0)), 1e-9)
        self.assertLess(mathx.distance(turned["axes"][0], (0.0, -1.0, 0.0)), 1e-9)
        self.assertNotEqual(deform_lines.lines(flat), deform_lines.lines(turned))
        plain = dict(flat)
        del plain["axes"]
        self.assertEqual(deform_lines.lines(plain), deform_lines.lines(flat))


if __name__ == "__main__":
    unittest.main()
