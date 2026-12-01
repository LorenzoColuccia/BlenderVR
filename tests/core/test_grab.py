import math
import unittest

import fakes
from vrmodeler.core import mathx
from vrmodeler.core.session import Session

TOWARD_FAR = mathx.q_look((0.0, 0.0, -1.0))


class GrabTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Cube", (0.0, 0.0, 1.0), radius=0.1)
        self.scene.add("Far", (0.0, 0.0, -5.0), radius=0.5)
        self.pulses = []
        self.session = Session(self.scene, haptics=lambda *a: self.pulses.append(a))

    def step(self, t, right=None, left=None):
        return self.session.step(fakes.frame(t, right=right, left=left))

    def test_near_grab_follows_hand_and_commits(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95)))
        self.assertEqual(self.session.grab.view()["near"], {"right": "Cube"})
        self.step(1, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        turn = mathx.q_from_axis_angle((0, 0, 1), math.pi / 2)
        self.step(2, fakes.hand_at((1.0, 0.0, 0.95), rot=turn, squeeze=1.0))
        loc, rot = self.scene.get_pose("Cube")
        self.assertTrue(mathx.distance(loc, (1.0, 0.0, 1.0)) < 1e-9)
        self.assertLess(mathx.q_angle(rot, turn), 1e-6)
        self.assertEqual(self.scene.undo_steps, ["VR Select"])
        self.step(3, fakes.hand_at((1.0, 0.0, 0.95), rot=turn))
        self.assertEqual(self.scene.undo_steps, ["VR Select", "VR Move"])
        self.assertEqual(self.scene.selection, ["Cube"])
        self.assertEqual([p[0] for p in self.pulses], ["right", "right"])

    def test_squeeze_far_from_objects_is_left_for_navigation(self):
        events = self.step(0, fakes.hand_at((0.0, 0.0, 0.0), squeeze=1.0))
        self.assertEqual([e.button for e in events], ["squeeze"])
        self.assertEqual(self.session.grab.view()["held"], {})

    def test_trigger_click_selects_without_moving(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.0), trigger=1.0))
        self.step(1, fakes.hand_at((0.0, 0.0, 0.0)))
        self.assertEqual(self.scene.selection, ["Far"])
        self.assertEqual(self.scene.undo_steps, ["VR Select"])
        self.assertEqual(self.scene.get_pose("Far")[0], (0.0, 0.0, -5.0))

    def test_trigger_drag_moves_far_object(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.0), trigger=1.0))
        self.step(1, fakes.hand_at((1.0, 0.0, 0.0), trigger=1.0))
        self.step(2, fakes.hand_at((1.0, 0.0, 0.0)))
        self.assertTrue(mathx.distance(self.scene.get_pose("Far")[0], (1.0, 0.0, -5.0)) < 1e-9)
        self.assertEqual(self.session.commands.history[-1]["name"], "object.set_poses")

    def test_stick_pushes_while_dragging(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.0), trigger=1.0))
        self.step(1.0, fakes.hand_at((0.0, 0.0, 0.0), trigger=1.0, stick=(0.0, 1.0)))
        far = self.scene.get_pose("Far")[0]
        self.assertAlmostEqual(far[2], -5.0 * math.exp(1.5), places=6)

    def test_trigger_on_empty_deselects(self):
        self.scene.selection = ["Cube"]
        sideways = fakes.hand_at((0.0, 0.0, 0.0), rot=mathx.q_look((1.0, 0.0, 0.0)), trigger=1.0)
        self.step(0, sideways)
        self.assertEqual(self.scene.selection, [])
        self.assertEqual(self.scene.undo_steps, ["VR Deselect"])

    def test_group_move_keeps_selection(self):
        self.scene.selection = ["Cube", "Far"]
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        self.step(1, fakes.hand_at((0.0, 2.0, 0.95), squeeze=1.0))
        self.step(2, fakes.hand_at((0.0, 2.0, 0.95)))
        self.assertTrue(mathx.distance(self.scene.get_pose("Far")[0], (0.0, 2.0, -5.0)) < 1e-9)
        self.assertEqual(self.scene.undo_steps, ["VR Move"])
        self.assertEqual(len(self.session.commands.history[-1]["params"]["items"]), 2)

    def test_reach_follows_navigation_scale(self):
        hand = fakes.hand_at((0.0, 0.0, 0.5))
        self.step(0, hand)
        self.assertEqual(self.session.grab.view()["near"], {})
        f = fakes.frame(1, right=fakes.hand_at((0.0, 0.0, 0.5)))
        f.nav = ((0.0, 0.0, 0.0), mathx.IDENTITY_Q, 4.0)
        self.session.step(f)
        self.assertEqual(self.session.grab.view()["near"], {"right": "Cube"})

    def test_same_object_cannot_be_held_twice(self):
        near = (0.0, 0.0, 0.95)
        self.step(0, fakes.hand_at(near, squeeze=1.0), fakes.hand_at(near, squeeze=1.0))
        self.assertEqual(len(self.session.grab.view()["held"]), 1)

    def test_close_without_commit_restores(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        self.step(1, fakes.hand_at((3.0, 0.0, 0.95), squeeze=1.0))
        self.session.close(commit=False)
        self.assertEqual(self.scene.get_pose("Cube")[0], (0.0, 0.0, 1.0))
        self.assertEqual(self.scene.undo_steps, ["VR Select"])

    def test_close_with_commit_keeps_position(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        self.step(1, fakes.hand_at((3.0, 0.0, 0.95), squeeze=1.0))
        self.session.close(commit=True)
        self.assertTrue(mathx.distance(self.scene.get_pose("Cube")[0], (3.0, 0.0, 1.0)) < 1e-9)
        self.assertEqual(self.scene.undo_steps, ["VR Select", "VR Move"])

    def test_undo_button_drops_hold_without_restoring(self):
        self.step(0, fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0))
        self.step(1, fakes.hand_at((2.0, 0.0, 0.95), squeeze=1.0))
        self.scene.set_pose("Cube", ((7.0, 7.0, 7.0), mathx.IDENTITY_Q))
        hand = fakes.hand_at((3.0, 0.0, 0.95), squeeze=1.0)
        hand.a = 1.0
        self.step(2, hand)
        self.assertEqual(self.session.grab.view()["held"], {})
        self.assertEqual(self.scene.get_pose("Cube")[0], (7.0, 7.0, 7.0))
        self.assertEqual(self.session.undo_watch.seen, 1)
        self.step(3, fakes.hand_at((4.0, 0.0, 0.95)))
        self.assertEqual(self.scene.undo_steps, ["VR Select"])

if __name__ == "__main__":
    unittest.main()
