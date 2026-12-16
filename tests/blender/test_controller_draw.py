import unittest
from dataclasses import replace

import bl

from vrmodeler.blender import blade_draw
from vrmodeler.core import controller_model, mathx
from vrmodeler.core.inputs import Frame

CLAY = {"side": "right", "center": (0.0, 0.0, 0.0), "right": (1.0, 0.0, 0.0), "up": (0.0, 1.0, 0.0),
        "kind": "sphere", "sign": "add", "radius": 0.05, "state": "ready", "points": []}


class ControllerBatchTests(unittest.TestCase):
    def hand(self, active=True, **values):
        return replace(bl.hand((0.1, 0.2, 1.0)), active=active, **values)

    def test_every_active_hand_is_drawn_as_one_solid_controller(self):
        frame = Frame(left=self.hand(), right=self.hand())
        found = blade_draw.batches({"frame": frame})
        self.assertEqual(len(found), 2)
        for batch in found:
            self.assertEqual(len(batch), 3)
            self.assertTrue(batch[2])
            self.assertEqual(len(batch[0]), len(batch[1]))
        self.assertEqual(found[0], controller_model.batch(frame.left, "left", 1.0))
        self.assertEqual(found[1], controller_model.batch(frame.right, "right", 1.0))

    def test_a_hand_that_is_not_tracked_gets_no_controller(self):
        frame = Frame(left=self.hand(active=False), right=self.hand())
        found = blade_draw.batches({"frame": frame})
        self.assertEqual(found, [controller_model.batch(frame.right, "right", 1.0)])
        self.assertEqual(blade_draw.batches({"frame": Frame()}), [])

    def test_the_controllers_follow_the_world_scale(self):
        frame = Frame(right=self.hand(), nav=(mathx.ORIGIN, mathx.IDENTITY_Q, 2.0))
        found = blade_draw.batches({"frame": frame})
        self.assertEqual(found, [controller_model.batch(frame.right, "right", 2.0)])

    def test_the_pressed_buttons_reach_the_picture(self):
        idle = blade_draw.batches({"frame": Frame(right=self.hand())})
        down = blade_draw.batches({"frame": Frame(right=self.hand(a=1.0, stick=(1.0, 0.0)))})
        self.assertNotEqual(idle, down)
        self.assertEqual(len(idle[0][0]), len(down[0][0]))

    def test_the_controllers_come_after_the_translucent_things_so_they_are_never_hidden(self):
        frame = Frame(right=self.hand())
        found = blade_draw.batches({"shapes": [CLAY], "frame": frame})
        self.assertEqual([len(batch) for batch in found], [2, 3])


if __name__ == "__main__":
    unittest.main()
