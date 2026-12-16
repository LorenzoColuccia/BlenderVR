import math
import unittest

import fakes

from vrmodeler.core import knife, knife_lines, mathx, overlay
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import BRUSH, KNIFE
from vrmodeler.core.undolog import Entry

LEVEL = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))


def pen(x, y=0.0, trigger=0.0):
    return fakes.hand_at((x, y, 1.0), rot=LEVEL, trigger=trigger)


def arc(count=24):
    return [(-0.15 + 0.3 * i / count, 0.04 * math.sin(math.pi * i / count))
            for i in range(count + 1)]


class KnifeToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.scene.sculpt_object = "Blob"
        self.buzz, self.notes = [], []
        self.session = Session(self.scene, haptics=lambda *args: self.buzz.append(args))
        self.session.knife.note = lambda kind, data: self.notes.append((kind, data))
        self.session.tool_state.choose(KNIFE)
        self.t = 0

    def step(self, hand):
        self.t += 1
        return self.session.step(fakes.frame(self.t, right=hand))

    def draw(self, path, final_trigger=0.0):
        self.step(pen(*path[0]))
        for x, y in path:
            self.step(pen(x, y, trigger=0.9))
        self.step(pen(path[-1][0], path[-1][1], trigger=final_trigger))

    def test_a_marker_follows_the_hand_while_nothing_is_drawn(self):
        self.step(pen(0.0))
        item = self.session.view()["knives"][0]
        self.assertEqual((item["side"], item["state"], item["path"]), ("right", "ready", []))
        self.assertLess(mathx.distance(item["tip"], (0.0, 0.0, 0.7)), 1e-9)
        self.assertEqual(len(knife_lines.lines(item)), 6)
        self.assertEqual(knife_lines.beam_triangles(item), [])

    def test_the_curve_and_a_beam_perpendicular_to_it_show_while_drawing(self):
        self.step(pen(*arc()[0]))
        for x, y in arc()[:14]:
            self.step(pen(x, y, trigger=0.9))
        item = self.session.view()["knives"][0]
        self.assertEqual(item["state"], "active")
        self.assertGreater(len(item["path"]), 2)
        self.assertAlmostEqual(abs(item["normal"][2]), 1.0, places=4)
        self.assertFalse(item["closed"])
        triangles = knife_lines.beam_triangles(item)
        self.assertEqual(len(triangles) % 3, 0)
        self.assertGreater(len(triangles), 0)
        zs = [point[2] for point, _ in triangles]
        self.assertAlmostEqual(max(zs) - min(zs), 2.0 * knife_lines.HALF, places=6)

    def test_a_loop_is_shown_closed(self):
        loop = [(0.1 * math.cos(2.0 * math.pi * i / 30), 0.1 * math.sin(2.0 * math.pi * i / 30))
                for i in range(31)]
        self.step(pen(*loop[0]))
        for x, y in loop:
            self.step(pen(x, y, trigger=0.9))
        item = self.session.view()["knives"][0]
        self.assertTrue(item["closed"])
        coords = knife_lines.lines(item)
        self.assertEqual(coords[-2:], [item["path"][-1], item["path"][0]])

    def test_releasing_the_trigger_cuts_once_with_one_undo_entry(self):
        self.draw(arc())
        self.assertEqual(len(self.scene.knives), 1)
        points, hint, scale = self.scene.knives[0]
        self.assertGreater(len(points), 10)
        self.assertEqual(scale, 1.0)
        self.assertLess(mathx.distance(hint, (0.0, 0.0, -1.0)), 1e-6)
        self.assertLess(mathx.distance(points[0], (-0.15, 0.0, 0.7)), 1e-9)
        self.assertEqual(self.session.undo_log.last(), Entry("knife", 2))
        self.assertEqual(self.notes, [("knife", {"points": len(points), "done": True})])
        self.assertEqual((self.session.knife.cuts, self.session.knife.failed), (1, 0))
        self.assertEqual([amplitude for _, amplitude, _ in self.buzz], [0.2, 0.6])
        self.assertEqual(self.session.view()["knives"][0]["state"], "ready")

    def test_the_hint_is_the_average_direction_of_the_hand(self):
        tilted = mathx.q_look(mathx.normalize((0.4, 0.0, -1.0)), up=(0.0, 1.0, 0.0))
        self.step(fakes.hand_at((-0.15, 0.0, 1.0), rot=tilted))
        for x, y in arc():
            self.step(fakes.hand_at((x, y, 1.0), rot=tilted, trigger=0.9))
        self.step(fakes.hand_at((0.15, 0.0, 1.0), rot=tilted))
        hint = self.scene.knives[0][1]
        self.assertLess(mathx.distance(hint, mathx.normalize((0.4, 0.0, -1.0))), 1e-6)

    def test_a_very_short_curve_is_refused_without_asking_the_scene(self):
        self.draw([(0.0, 0.0), (0.005, 0.0), (0.01, 0.0)])
        self.assertEqual(self.scene.knives, [])
        self.assertEqual(self.session.tool_state.note, "Draw a longer curve")
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual((self.session.knife.cuts, self.session.knife.failed), (0, 1))

    def test_a_refused_cut_leaves_a_note_and_no_undo_entry(self):
        self.scene.knife_result = (False, "The beam does not cross the object", 0)
        self.draw(arc())
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.session.tool_state.note, "The beam does not cross the object")
        self.assertAlmostEqual(self.buzz[-1][1], 0.1)
        self.scene.knife_result = (True, "Cut in two", 2)
        self.draw(arc())
        self.assertEqual(self.session.tool_state.note, "Cut in two")

    def test_the_trigger_is_not_used_for_brush_strokes_while_the_knife_is_on(self):
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.draw(arc())
        self.assertEqual(self.scene.dabs, [])
        self.assertEqual(self.session.view()["brushes"], [])

    def test_the_brush_gets_the_trigger_back_when_the_tool_changes(self):
        self.scene.hit_distance = 0.5
        self.scene.touch_anywhere = True
        self.session.tool_state.choose(BRUSH)
        self.draw(arc())
        self.assertEqual(self.scene.knives, [])
        self.assertEqual(self.session.view()["knives"], [])
        self.assertTrue(self.scene.dabs)

    def test_without_a_sculpt_target_nothing_shows_and_nothing_is_cut(self):
        self.scene.sculpt_object = None
        self.draw(arc())
        self.assertEqual(self.scene.knives, [])
        self.assertEqual(self.session.view()["knives"], [])

    def test_the_overlay_draws_the_curve_in_the_knife_colours(self):
        self.step(pen(*arc()[0]))
        for x, y in arc()[:10]:
            self.step(pen(x, y, trigger=0.9))
        view = self.session.view()
        found = [s for s in overlay.segments(view) if s[0] == knife_lines.COLORS["active"]]
        self.assertEqual(len(found), 1)
        self.assertFalse(found[0][2])
        self.assertGreater(len(found[0][1]), 6)

    def test_the_stroke_is_thinned_when_it_gets_very_long(self):
        self.step(pen(0.0))
        for i in range(900):
            self.step(pen(0.01 * i, 0.03 * math.sin(i * 0.05), trigger=0.9))
        self.assertLessEqual(len(self.session.knife.stroke["points"]), 400)
        self.assertGreater(self.session.knife.stroke["spacing"], knife.SPACING)


if __name__ == "__main__":
    unittest.main()
