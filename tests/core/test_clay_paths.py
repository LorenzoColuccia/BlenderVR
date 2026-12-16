import unittest

from test_clay_tool import ClayBase, pen

from vrmodeler.core.quickmode import INVERT


class StabilizerTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False
        self.session.sculpt.stabilize = 0.05

    def test_the_clay_trails_the_hand_by_the_rope_length(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.5, trigger=0.9))
        self.assertAlmostEqual(self.scene.volumes[0].points[-1][0], 0.5 - 0.05, places=6)

    def test_without_the_stabilizer_the_clay_sits_under_the_hand(self):
        self.session.sculpt.stabilize = 0.0
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.5, trigger=0.9))
        self.assertAlmostEqual(self.scene.volumes[0].points[-1][0], 0.5, places=6)

    def test_the_erasing_preview_trails_the_hand_by_the_rope_length_too(self):
        self.tools.sign = "subtract"
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.5, trigger=0.9))
        tip = self.session.view()["shapes"][0]["points"][-1]
        self.assertAlmostEqual(tip[0], 0.5 - 0.05, places=6)


class OtherPathsTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False

    def test_erasing_does_not_open_a_volume(self):
        self.tools.sign = "subtract"
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.assertEqual(self.scene.volumes, [])
        self.assertEqual(self.scene.stamps, 1)

    def test_the_invert_button_held_at_the_press_erases_instead_of_growing(self):
        self.session.quick.hold("left:a", INVERT, True)
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.assertEqual(self.scene.volumes, [])
        self.assertEqual(self.scene.shapes[0][1], "subtract")

    def test_single_does_not_open_a_volume(self):
        self.tools.clay_single = True
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.assertEqual(self.scene.volumes, [])
        self.assertEqual(self.scene.stamps, 1)


if __name__ == "__main__":
    unittest.main()
