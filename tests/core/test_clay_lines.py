import unittest

import fakes

from vrmodeler.core import clay_lines, mathx, overlay
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import SHAPE

CENTER = (0.0, 0.0, 1.0)


class ClayLinesTests(unittest.TestCase):
    def item(self, **values):
        base = {"side": "right", "center": CENTER, "right": (1.0, 0.0, 0.0),
                "up": (0.0, 1.0, 0.0), "kind": "sphere", "sign": "add", "radius": 0.05,
                "state": "ready", "points": []}
        return dict(base, **values)

    def spans(self, triangles):
        points = [p for p, _ in triangles]
        return [(min(p[i] for p in points), max(p[i] for p in points)) for i in range(3)]

    def test_the_ghost_is_green_for_add_and_red_for_subtract(self):
        add, sub = self.item(), self.item(sign="subtract")
        self.assertEqual(clay_lines.rgb(add), clay_lines.RGB["add"])
        self.assertEqual(clay_lines.rgb(sub), clay_lines.RGB["subtract"])
        self.assertNotEqual(clay_lines.RGB["add"], clay_lines.RGB["subtract"])

    def test_the_ghost_stays_faint_and_the_stroke_is_a_little_stronger(self):
        ready, active = clay_lines.alpha(self.item()), clay_lines.alpha(self.item(state="active"))
        self.assertTrue(0.0 < ready < active < 0.5)

    def test_a_ball_is_a_solid_of_triangles_that_fills_its_radius(self):
        triangles = clay_lines.triangles(self.item())
        self.assertGreater(len(triangles), 100)
        self.assertEqual(len(triangles) % 3, 0)
        self.assertEqual({weight for _, weight in triangles}, {1.0})
        for point, _ in triangles:
            self.assertLessEqual(mathx.distance(point, CENTER), 0.05 + 1e-9)
        for (low, high), middle in zip(self.spans(triangles), CENTER):
            self.assertAlmostEqual(high - low, 0.1, places=6)
            self.assertAlmostEqual((high + low) / 2.0, middle, places=6)

    def test_a_cube_is_twelve_triangles_of_the_right_size(self):
        triangles = clay_lines.triangles(self.item(kind="cube"))
        self.assertEqual(len(triangles), 36)
        for low, high in self.spans(triangles):
            self.assertAlmostEqual(high - low, 0.1, places=6)

    def test_a_stroke_is_one_solid_along_its_path_with_a_bounded_size(self):
        sizes = []
        for count in (3, 60, 300, 1000):
            points = [(i * 0.01, 0.0, 1.0) for i in range(count)]
            triangles = clay_lines.triangles(self.item(points=points, state="active"))
            sizes.append(len(triangles))
            low, high = self.spans(triangles)[0]
            self.assertAlmostEqual(low, -0.05, places=6)
            self.assertAlmostEqual(high, (count - 1) * 0.01 + 0.05, places=6)
        self.assertLess(max(sizes), 12000)

    def test_a_curved_stroke_stays_cheap_enough_for_every_frame(self):
        points = [(0.2 * mathx.math.cos(i / 40.0), 0.2 * mathx.math.sin(i / 40.0), 1.0) for i in range(400)]
        self.assertLess(len(clay_lines.triangles(self.item(points=points, state="active"))), 40000)

    def test_sampling_keeps_both_ends_and_a_bounded_number_of_points(self):
        self.assertEqual(clay_lines.sample([(0.0, 0.0, 0.0)] * 5), [(0.0, 0.0, 0.0)] * 5)
        picked = clay_lines.sample([(float(i), 0.0, 0.0) for i in range(300)])
        self.assertEqual((picked[0], picked[-1]), ((0.0, 0.0, 0.0), (299.0, 0.0, 0.0)))
        self.assertLessEqual(len(picked), clay_lines.PREVIEW_POINTS + 1)

    def test_the_view_carries_the_clay_and_the_overlay_leaves_it_to_the_triangle_pass(self):
        scene = fakes.FakeScene()
        scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        scene.sculpt_object = "Blob"
        session = Session(scene)
        session.tool_state.choose(SHAPE)
        session.step(fakes.frame(0, right=fakes.hand_at(CENTER)))
        view = session.view()
        self.assertEqual(len(view["shapes"]), 1)
        self.assertEqual(view["shapes"][0]["state"], "ready")
        colours = {tuple(s[0][:3]) for s in overlay.segments(view)}
        self.assertNotIn(clay_lines.RGB["add"], colours)


if __name__ == "__main__":
    unittest.main()
