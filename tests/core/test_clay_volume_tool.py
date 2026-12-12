import unittest

import fakes
from test_clay_tool import ClayBase, pen

from vrmodeler.core import clay_flow
from vrmodeler.core.undolog import Entry


class VolumeToolTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False

    def hold(self, t, x, trigger=0.9):
        self.step(t, pen(x, trigger=trigger))

    def test_the_press_opens_one_volume_with_the_look_of_the_stroke_and_lays_nothing_yet(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.assertEqual(len(self.scene.volumes), 1)
        volume = self.scene.volumes[0]
        self.assertEqual((volume.kind, volume.radius), ("sphere", self.session.sculpt.world_radius()))
        self.assertEqual(volume.points[0], volume.points[-1])
        self.assertEqual((self.scene.stamps, self.scene.commits), (0, 0))

    def test_the_volume_grows_every_frame_not_only_every_interval(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.hold(1.0, 0.0)
        for i in range(1, 7):
            self.hold(1.0 + i * clay_flow.INTERVAL / 20.0, i * radius)
        volume = self.scene.volumes[0]
        self.assertEqual(len(volume.points), 8)
        self.assertEqual(len(volume.pumped), 7)
        self.assertEqual(volume.pumped[-1], volume.points[-1])
        self.assertEqual(self.scene.stamps, 0)

    def test_the_volume_is_shown_while_it_grows_and_the_ghost_keeps_only_the_ball(self):
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["volumes"], [])
        self.hold(1, 0.0)
        self.hold(2, 0.5)
        view = self.session.view()
        self.assertEqual(view["volumes"], [self.scene.volumes[0]])
        self.assertEqual((view["shapes"][0]["state"], view["shapes"][0]["points"]), ("active", []))
        self.step(3, pen(0.5))
        self.assertEqual(self.session.view()["volumes"], [])

    def test_releasing_settles_the_volume_and_lays_it_once_as_one_undo_entry(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.5)
        self.step(3, pen(0.5))
        volume = self.scene.volumes[0]
        self.assertEqual(volume.settled, 1)
        self.assertEqual((self.scene.stamps, self.scene.commits, self.scene.remeshes), (1, 1, 0))
        shape, sign = self.scene.shapes[0]
        self.assertEqual((sign, shape["grown"]), ("add", len(volume.points)))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))

    def test_landing_a_stroke_twice_lays_it_only_once(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        stroke = self.session.shape.stroke
        self.session.shape.land(stroke)
        self.session.shape.land(stroke)
        self.assertEqual((self.scene.stamps, self.scene.volumes[0].settled), (1, 1))

    def test_with_keep_uniform_the_lay_down_is_followed_by_one_remesh(self):
        self.tools.uniform = True
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.step(2, pen(0.0))
        self.assertEqual((self.scene.stamps, self.scene.commits, self.scene.remeshes), (1, 1, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 2))

    def test_losing_the_hand_lays_what_grew_without_a_remesh(self):
        self.tools.uniform = True
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.3)
        self.session.step(fakes.frame(3, right=fakes.Hand()))
        self.assertEqual((self.scene.stamps, self.scene.commits, self.scene.remeshes), (1, 1, 0))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))
        self.assertEqual(self.scene.volumes[0].settled, 1)

    def test_a_refusal_when_laying_down_says_why_and_leaves_no_undo_entry(self):
        self.scene.stamp_result = (False, "Mesh is not closed")
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.step(2, pen(0.0))
        self.assertEqual(self.tools.note, "Mesh is not closed")
        self.assertEqual((self.scene.commits, self.scene.remeshes), (0, 0))
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (0, 1))

    def test_a_volume_entirely_inside_the_clay_is_not_a_failure_to_report(self):
        self.scene.stamp_result = (False, "No change (inside or bad mesh)")
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.step(2, pen(0.0))
        self.assertIsNone(self.tools.note)

    def test_the_press_buzzes_and_the_growth_buzzes_at_the_flow_interval(self):
        buzz = []
        self.session.shape.haptics = lambda side, amplitude, seconds: buzz.append(amplitude)
        self.step(0, pen(0.0))
        self.hold(1.0, 0.0)
        self.hold(1.0 + clay_flow.INTERVAL / 2.0, 0.1)
        self.assertEqual(buzz, [0.2])
        self.hold(1.0 + clay_flow.INTERVAL * 1.01, 0.2)
        self.assertEqual(len(buzz), 2)

    def test_a_volume_that_gets_too_big_is_laid_and_the_stroke_goes_on_in_a_new_one(self):
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.scene.volumes[0].limit = 3
        self.hold(2, 0.1)
        self.hold(3, 0.2)
        self.assertEqual((len(self.scene.volumes), self.scene.stamps), (2, 1))
        first, second = self.scene.volumes
        self.assertEqual(second.points[0], first.points[-1])
        self.assertEqual((first.settled, second.settled), (1, 0))
        self.hold(4, 0.3)
        self.step(5, pen(0.3))
        self.assertEqual((self.scene.stamps, self.scene.commits), (2, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))
        self.assertEqual((self.session.shape.placed, self.session.shape.failed), (1, 0))

    def test_the_first_stroke_from_nothing_is_one_creation_with_the_whole_volume(self):
        self.scene.sculpt_object = None
        self.tools.clay_new = True
        self.step(0, pen(0.0))
        self.hold(1, 0.0)
        self.hold(2, 0.3)
        self.assertEqual(self.scene.clays, [])
        self.step(3, pen(0.3))
        self.assertEqual(len(self.scene.clays), 1)
        self.assertEqual(self.scene.clays[0][0]["grown"], len(self.scene.volumes[0].points))
        self.assertEqual(self.scene.stamps, 0)


if __name__ == "__main__":
    unittest.main()
