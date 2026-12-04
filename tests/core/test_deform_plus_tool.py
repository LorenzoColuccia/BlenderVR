import math
import unittest

import fakes

from vrmodeler.core import deform_spec, mathx
from vrmodeler.core.deform_tool import NO_DIRECTION
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import DEFORM

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


class DeformPlusToolTests(unittest.TestCase):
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

    def at(self, x=0.0, y=0.0, z=1.0, degrees=0.0, trigger=0.9):
        roll = mathx.q_from_axis_angle((0.0, 0.0, -1.0), math.radians(degrees))
        return fakes.hand_at((x, y, z), rot=mathx.q_mul(roll, LEVEL), trigger=trigger)

    def press(self, **kwargs):
        self.step(self.at(trigger=0.0, **kwargs))
        self.step(self.at(**kwargs))

    def turned(self):
        return math.degrees(mathx.q_angle(mathx.IDENTITY_Q, self.calls("move")[-1][2]))

    def test_the_defaults_are_a_smooth_rigid_grab(self):
        self.press()
        self.assertEqual(self.scene.deform_modes, [("smooth", False)])

    def test_the_falloff_and_the_continuous_switch_go_to_the_grab(self):
        self.session.tool_state.deform_falloff = "sharp"
        self.session.tool_state.deform_continuous = True
        self.press()
        self.assertEqual(self.scene.deform_modes, [("sharp", True)])

    def test_a_rigid_grab_sends_the_turn_since_the_press(self):
        self.press()
        self.step(self.at(degrees=30.0))
        self.step(self.at(degrees=60.0))
        self.assertAlmostEqual(self.turned(), 60.0, places=4)

    def test_a_continuous_grab_sends_only_the_turn_since_the_last_move(self):
        self.session.tool_state.deform_continuous = True
        self.press()
        self.step(self.at(degrees=30.0))
        self.assertAlmostEqual(self.turned(), 30.0, places=4)
        self.step(self.at(degrees=60.0))
        self.assertAlmostEqual(self.turned(), 30.0, places=4)
        self.step(self.at(degrees=60.0))
        self.assertEqual(len(self.calls("move")), 2)

    def test_a_continuous_grab_keeps_the_turn_the_other_way_short(self):
        self.session.tool_state.deform_continuous = True
        self.press()
        self.step(self.at(degrees=-40.0))
        move = self.calls("move")[-1][2]
        self.assertGreaterEqual(move[0], 0.0)
        self.assertAlmostEqual(self.turned(), 40.0, places=4)

    def test_the_normal_switch_asks_the_scene_once_for_the_direction(self):
        self.press()
        self.assertEqual(self.scene.deform_pulls, 0)
        self.step(self.at(trigger=0.0))
        self.session.tool_state.deform_normal = True
        self.step(self.at())
        self.step(self.at(z=1.1))
        self.step(self.at(z=1.2))
        self.assertEqual(self.scene.deform_pulls, 1)

    def test_the_normal_constraint_keeps_only_the_motion_along_the_direction(self):
        self.session.tool_state.deform_normal = True
        self.press()
        self.step(self.at(x=0.1, y=0.05, z=0.8))
        moved = self.calls("move")[-1][1]
        self.assertLess(mathx.distance(moved, (0.0, 0.0, 0.5)), 1e-9)

    def test_a_sideways_move_with_the_constraint_sends_nothing(self):
        self.session.tool_state.deform_normal = True
        self.press()
        self.step(self.at(x=0.1, y=0.05))
        self.assertEqual(self.calls("move"), [])

    def test_the_constraint_follows_a_slanted_direction(self):
        self.scene.deform_normal = mathx.normalize((1.0, 0.0, 1.0))
        self.session.tool_state.deform_normal = True
        self.press()
        self.step(self.at(x=0.2, z=1.0))
        moved = self.calls("move")[-1][1]
        shift = mathx.sub(moved, (0.0, 0.0, 0.7))
        self.assertAlmostEqual(abs(mathx.dot(mathx.normalize(shift), self.scene.deform_normal)), 1.0)
        self.assertAlmostEqual(mathx.length(shift), 0.2 / math.sqrt(2.0), places=6)

    def test_the_constraint_switches_the_turn_off(self):
        self.session.tool_state.deform_normal = True
        self.press()
        self.step(self.at(degrees=40.0))
        self.assertEqual(self.calls("move"), [])
        self.step(self.at(degrees=40.0, z=0.8))
        self.assertAlmostEqual(self.turned(), 0.0, places=6)

    def test_without_a_clear_direction_the_grab_moves_freely_and_says_so(self):
        self.scene.deform_normal = None
        self.session.tool_state.deform_normal = True
        self.press()
        self.assertEqual(self.session.tool_state.note, NO_DIRECTION)
        self.step(self.at(x=0.1))
        self.assertLess(mathx.distance(self.calls("move")[-1][1], (0.1, 0.0, 0.7)), 1e-9)

    def test_the_note_of_a_finished_grab_names_the_options(self):
        self.session.tool_state.deform_falloff = "round"
        self.session.tool_state.deform_continuous = True
        self.session.tool_state.deform_normal = True
        self.press()
        self.step(self.at(z=0.9))
        self.step(self.at(trigger=0.0, z=0.9))
        data = self.notes[-1][1]
        self.assertEqual((data["falloff"], data["continuous"], data["normal"]), ("round", True, True))


class FalloffChoiceTests(unittest.TestCase):
    def test_the_cycle_visits_every_curve_and_comes_back(self):
        kind, seen = deform_spec.FALLOFF_KEYS[0], []
        for _ in deform_spec.FALLOFF_KEYS:
            seen.append(kind)
            kind = deform_spec.next_falloff(kind)
        self.assertEqual(tuple(seen), deform_spec.FALLOFF_KEYS)
        self.assertEqual(kind, deform_spec.FALLOFF_KEYS[0])

    def test_an_unknown_name_restarts_from_the_first(self):
        self.assertEqual(deform_spec.next_falloff("nonsense"), "smooth")
        self.assertEqual(deform_spec.falloff_text("nonsense"), "Falloff Smooth")

    def test_the_label_names_the_curve(self):
        self.assertEqual(deform_spec.falloff_text("sharp"), "Falloff Sharp")

    def test_the_curve_names_match_the_ones_the_blender_side_knows(self):
        self.assertEqual(deform_spec.FALLOFF_KEYS, ("smooth", "linear", "sharp", "round", "flat"))


if __name__ == "__main__":
    unittest.main()
