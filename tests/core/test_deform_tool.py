import unittest

import fakes

from vrmodeler.core import deform_lines, mathx, overlay
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import BRUSH, DEFORM
from vrmodeler.core.undolog import Entry

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def hand(x=0.0, y=0.0, trigger=0.0, side_z=1.0, **kwargs):
    return fakes.hand_at((x, y, side_z), rot=LEVEL, trigger=trigger, **kwargs)


class DeformToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.buzz, self.notes = [], []
        self.session = Session(self.scene, haptics=lambda *args: self.buzz.append(args))
        self.session.deform.note = lambda kind, data: self.notes.append((kind, data))
        self.session.tool_state.choose(DEFORM)
        self.t = 0

    def step(self, right=None, left=None):
        self.t += 1
        return self.session.step(fakes.frame(self.t, right=right, left=left))

    def calls(self, name):
        return [c for c in self.scene.deform_calls if c[0] == name]

    def test_a_sphere_sits_in_front_of_the_hand_at_the_chosen_distance(self):
        self.step(hand(0.1))
        item = self.session.view()["spheres"][0]
        self.assertEqual((item["side"], item["state"]), ("right", "ready"))
        self.assertLess(mathx.distance(item["center"], (0.1, 0.0, 0.7)), 1e-9)
        self.assertAlmostEqual(item["radius"], self.session.sculpt.world_radius())
        self.session.tool_state.deform_distance = 0.5
        self.step(hand(0.1))
        self.assertLess(mathx.distance(self.session.view()["spheres"][0]["center"], (0.1, 0.0, 0.5)), 1e-9)

    def test_the_distance_and_the_radius_follow_the_world_scale(self):
        nav = (mathx.IDENTITY_POSE[0], mathx.IDENTITY_POSE[1], 2.0)
        self.session.step(fakes.Frame(t=1, right=hand(0.0), nav=nav))
        item = self.session.view()["spheres"][0]
        self.assertLess(mathx.distance(item["center"], (0.0, 0.0, 0.4)), 1e-9)
        self.assertAlmostEqual(item["radius"], 0.05 * 2.0)

    def test_a_sphere_with_nothing_inside_is_marked(self):
        self.scene.deform_inside = 0
        self.step(hand(0.1), hand(-0.1))
        spheres = self.session.view()["spheres"]
        self.assertEqual([(s["side"], s["state"], s["count"]) for s in spheres], [("right", "miss", 0)])

    def test_the_trigger_grabs_what_is_inside_and_the_hand_moves_it(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        begun = self.calls("begin")
        self.assertEqual(len(begun), 1)
        self.assertEqual(begun[0][3], 1.0)
        self.assertEqual(self.session.view()["spheres"][0]["state"], "active")
        self.step(hand(0.1, 0.05, trigger=0.9))
        moved = self.calls("move")
        self.assertLess(mathx.distance(moved[-1][1], (0.1, 0.05, 0.7)), 1e-9)
        self.assertEqual(self.calls("end"), [])

    def test_the_strength_goes_to_the_grab(self):
        self.session.tool_state.deform_strength = 0.4
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.assertEqual(self.calls("begin")[0][3], 0.4)

    def test_releasing_the_trigger_ends_the_grab_with_one_undo_entry(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(hand(0.1, trigger=0.9))
        self.step(hand(0.1))
        self.assertEqual(len(self.calls("end")), 1)
        self.assertEqual(self.session.undo_log.last(), Entry("deform", 1))
        self.assertEqual(self.session.tool_state.note, "Deformed 5 vertices")
        self.assertEqual(self.notes[-1][0], "deform")
        self.assertEqual(self.notes[-1][1]["done"], True)
        self.assertAlmostEqual(self.notes[-1][1]["moved_cm"], 10.0)

    def test_a_press_on_an_empty_sphere_does_nothing_and_says_so(self):
        self.scene.deform_inside = 0
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(hand(0.1, trigger=0.9))
        self.step(hand(0.1))
        self.assertEqual((self.calls("move"), self.calls("end")), ([], []))
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.session.tool_state.note, "Nothing inside the sphere")
        self.assertTrue(self.buzz)

    def test_a_refused_press_says_why_instead_of_the_empty_sphere_text(self):
        self.scene.deform_inside = 0
        self.scene.deform_reason = "Deform needs a mesh without shape keys"
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.assertEqual(self.session.tool_state.note, "Deform needs a mesh without shape keys")

    def test_a_hand_that_does_not_move_sends_no_move(self):
        self.step(hand(0.0))
        for _ in range(3):
            self.step(hand(0.0, trigger=0.9))
        self.assertEqual(self.calls("move"), [])

    def test_a_grab_that_changed_nothing_costs_no_undo_entry(self):
        self.scene.deform_result = (False, None, 0)
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(hand(0.0))
        self.assertEqual(self.session.undo_log.last(), None)
        self.assertEqual(self.notes[-1][1]["done"], False)

    def test_the_hand_losing_tracking_ends_the_grab(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(fakes.Hand())
        self.assertEqual(len(self.calls("end")), 1)

    def test_switching_tool_ends_the_grab_and_hides_the_sphere(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.session.tool_state.choose(BRUSH)
        self.step(hand(0.0, trigger=0.9))
        self.assertEqual(len(self.calls("end")), 1)
        self.assertEqual(self.session.view()["spheres"], [])

    def test_a_second_press_while_grabbing_does_not_start_another_grab(self):
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.step(hand(0.0, trigger=0.0))
        self.step(hand(0.0, trigger=0.9))
        self.assertEqual((len(self.calls("begin")), len(self.calls("end"))), (2, 1))

    def test_the_stick_resizes_the_sphere_but_not_during_a_grab(self):
        self.step(hand(0.0, stick=(0.0, 1.0)))
        self.step(hand(0.0, stick=(0.0, 1.0)))
        self.assertGreater(self.session.sculpt.radius, 0.05)
        self.step(hand(0.0, trigger=0.9))
        held = self.session.sculpt.radius
        self.step(hand(0.0, trigger=0.9, stick=(0.0, -1.0)))
        self.step(hand(0.0, trigger=0.9, stick=(0.0, -1.0)))
        self.assertEqual(self.session.sculpt.radius, held)
        self.step(hand(0.0, stick=(0.0, -1.0)))
        self.step(hand(0.0, stick=(0.0, -1.0)))
        self.assertLess(self.session.sculpt.radius, held)

    def test_the_probe_runs_every_few_frames_not_every_frame(self):
        for _ in range(9):
            self.step(hand(0.0))
        self.assertLessEqual(len(self.calls("probe")), 4)
        self.assertGreaterEqual(len(self.calls("probe")), 3)

    def test_without_a_sculpt_target_nothing_is_shown_or_sent(self):
        self.scene.sculpt_object = None
        self.step(hand(0.0))
        self.step(hand(0.0, trigger=0.9))
        self.assertEqual(self.session.view()["spheres"], [])
        self.assertEqual(self.scene.deform_calls, [])

    def test_the_sphere_is_hidden_where_the_panel_covers_the_hand(self):
        self.step(hand(0.0))
        fakes.open_menu(self)
        self.step(hand(0.0))
        self.assertEqual(self.session.menu.covers("right"), not self.session.view()["spheres"])

    def test_the_sphere_is_drawn_as_three_rings_and_a_translucent_ball(self):
        self.step(hand(0.0))
        item = self.session.view()["spheres"][0]
        lines = deform_lines.lines(item)
        self.assertEqual(len(lines) % 2, 0)
        for point in lines[:-6]:
            self.assertAlmostEqual(mathx.distance(point, item["center"]), item["radius"], places=6)
        triangles = deform_lines.triangles(item)
        self.assertEqual(len(triangles), 6 * deform_lines.LONGITUDES * deform_lines.LATITUDES)
        for point, weight in triangles:
            self.assertAlmostEqual(mathx.distance(point, item["center"]), item["radius"], places=6)
        self.assertTrue(any(c[1] is lines or c[1] == lines for c in overlay.segments(
            dict(self.session.view(), frame=fakes.frame(1, right=hand(0.0))))))

    def test_the_colours_tell_ready_miss_and_active_apart(self):
        self.assertEqual(set(deform_lines.COLORS), {"ready", "miss", "active"})
        self.assertEqual(set(deform_lines.ALPHA), set(deform_lines.BALL_RGB))
        self.assertLess(deform_lines.ALPHA["miss"], deform_lines.ALPHA["ready"])
        self.assertLess(deform_lines.ALPHA["ready"], deform_lines.ALPHA["active"])


if __name__ == "__main__":
    unittest.main()
