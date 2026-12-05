import math
import unittest

import fakes

from vrmodeler.core import mathx, overlay, shape_lines
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import SHAPE


class ShapeOverlayTests(unittest.TestCase):
    def item(self, **values):
        base = {"side": "right", "center": (0.0, 0.0, 1.0), "right": (1.0, 0.0, 0.0),
                "up": (0.0, 1.0, 0.0), "kind": "sphere", "sign": "add", "radius": 0.05,
                "state": "ready", "points": []}
        return dict(base, **values)

    def test_the_ghost_is_drawn_green_for_add_and_red_for_subtract(self):
        add, sub = self.item(), self.item(sign="subtract")
        self.assertEqual(shape_lines.color(add), shape_lines.COLORS["add"])
        self.assertEqual(shape_lines.color(sub), shape_lines.COLORS["subtract"])
        self.assertNotEqual(shape_lines.COLORS["add"], shape_lines.COLORS["subtract"])

    def test_a_ball_is_three_circles_and_a_cube_is_twelve_edges(self):
        ball = shape_lines.lines(self.item())
        self.assertEqual(len(ball), 3 * 2 * shape_lines.SEGMENTS)
        for a, b in zip(ball[::2], ball[1::2]):
            self.assertAlmostEqual(mathx.distance(a, (0.0, 0.0, 1.0)), 0.05, places=9)
            self.assertLess(mathx.distance(a, b), 0.05)
        cube = shape_lines.lines(self.item(kind="cube"))
        self.assertEqual(len(cube), 24)
        for a, b in zip(cube[::2], cube[1::2]):
            self.assertAlmostEqual(mathx.distance(a, b), 0.1, places=9)

    def test_a_stroke_adds_the_path_and_a_bounded_number_of_rings(self):
        stamp = len(shape_lines.lines(self.item()))
        limit = stamp + 2 * shape_lines.PREVIEW_POINTS + 2 * shape_lines.PREVIEW_SEGMENTS * (
            shape_lines.MAX_RINGS + 1)
        for count in (3, 60, 300, 1000):
            points = [(i * 0.01, 0.0, 1.0) for i in range(count)]
            for kind in ("sphere", "cube"):
                coords = shape_lines.lines(self.item(points=points, kind=kind, state="active"))
                self.assertGreater(len(coords), stamp if kind == "sphere" else 24)
                self.assertLessEqual(len(coords), limit + 24)
        self.assertEqual(shape_lines.sample([(0.0, 0.0, 0.0)] * 5), [(0.0, 0.0, 0.0)] * 5)
        picked = shape_lines.sample([(float(i), 0.0, 0.0) for i in range(300)])
        self.assertEqual((picked[0], picked[-1]), ((0.0, 0.0, 0.0), (299.0, 0.0, 0.0)))
        self.assertLessEqual(len(picked), shape_lines.PREVIEW_POINTS + 1)

    def test_the_overlay_draws_shapes_on_top_of_everything(self):
        scene = fakes.FakeScene()
        scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        scene.sculpt_object = "Blob"
        session = Session(scene)
        session.tool_state.choose(SHAPE)
        session.step(fakes.frame(0, right=fakes.hand_at((0.0, 0.0, 1.0))))
        view = session.view()
        found = [s for s in overlay.segments(view) if s[0] == shape_lines.COLORS["add"]]
        self.assertEqual(len(found), 1)
        self.assertFalse(found[0][2])
        self.assertTrue(math.isfinite(found[0][1][0][2]))


if __name__ == "__main__":
    unittest.main()
