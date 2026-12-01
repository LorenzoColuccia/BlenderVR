import unittest

import fakes
from vrmodeler.core import overlay
from vrmodeler.core.perf import FrameStats


def view(kind="sim", held=None, near=None, ray=None, errors=0, progress=None,
         world=(), boxes=(), nav_scale=None):
    return {
        "frame": fakes.frame(0, right=fakes.hand_at((0.0, 0.0, 0.0))),
        "held": held or {},
        "near": near or {},
        "ray": ray or {},
        "world_hands": list(world),
        "nav_scale": nav_scale,
        "boxes": list(boxes),
        "stats": FrameStats().summary(),
        "errors": errors,
        "last_error": "ValueError: boom",
        "kind": kind,
        "status": "running",
        "progress": progress,
    }


class OverlayTests(unittest.TestCase):
    def test_segments_only_for_active_hands(self):
        out = overlay.segments(view())
        self.assertEqual(len(out), 1)
        color, coords, depth = out[0]
        self.assertEqual(color, overlay.COLORS["idle"])
        self.assertTrue(depth)
        self.assertEqual(len(coords), 8)
        self.assertEqual(coords[1], (0.0, 0.0, -overlay.RAY_LENGTH))

    def test_ray_scales_with_navigation(self):
        v = view()
        v["frame"].nav = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 2.0)
        self.assertEqual(overlay.segments(v)[0][1][1], (0.0, 0.0, -2.0 * overlay.RAY_LENGTH))

    def test_state_colors(self):
        cases = [
            (view(ray={"right": "Cube"}), "hover"),
            (view(near={"right": "Cube"}), "hover"),
            (view(held={"right": ["Cube"]}), "held"),
            (view(world=["right"]), "world"),
        ]
        for v, state in cases:
            self.assertEqual(overlay.segments(v)[0][0], overlay.COLORS[state])

    def test_boxes(self):
        scene = fakes.FakeScene()
        scene.add("Cube", (0.0, 0.0, 0.0), radius=1.0)
        out = overlay.segments(view(boxes=[("selected", scene.box("Cube"))]))
        color, coords, depth = out[1]
        self.assertEqual(color, overlay.COLORS["selected"])
        self.assertTrue(depth)
        self.assertEqual(len(coords), 24)
        for a, b in zip(coords[::2], coords[1::2]):
            self.assertEqual(sum(1 for i in range(3) if a[i] != b[i]), 1)

    def test_brush_circles(self):
        v = view()
        v["brushes"] = [{"side": "right", "center": (1.0, 0.0, 0.0), "normal": (1.0, 1.0, 0.0),
                         "radius": 0.5, "state": "active"}]
        v["sculpt"] = {"radius_cm": 3.0, "strokes": 2, "dabs": 40, "failed": 1}
        color, coords, depth = overlay.segments(v)[1]
        self.assertEqual(color, overlay.COLORS["brush_active"])
        self.assertFalse(depth)
        self.assertEqual(len(coords), 2 * overlay.CIRCLE_SEGMENTS)
        normal = (0.5 ** 0.5, 0.5 ** 0.5, 0.0)
        for point in coords:
            offset = tuple(p - c for p, c in zip(point, (1.0, 0.0, 0.0)))
            self.assertAlmostEqual(sum(c * c for c in offset), 0.25)
            self.assertAlmostEqual(sum(o * n for o, n in zip(offset, normal)), 0.0)
        self.assertIn("sculpt: radius 3.0 cm  |  strokes 2  |  dabs 40  |  failed 1",
                      overlay.hud_lines(v))

    def test_hud_lines(self):
        held = {"right": ["A", "B", "C", "D", "E"]}
        lines = overlay.hud_lines(view(held=held, errors=2, progress=0.5, nav_scale=0.5,
                                       world=["left"]))
        self.assertIn("right: holding A, B, C +2", lines)
        self.assertIn("navigation scale 0.500  |  world held by: left  |  grab gain 1.0", lines)
        self.assertTrue(any(line.startswith("errors: 2") for line in lines))
        self.assertIn("replay 50%", lines)
        self.assertEqual(lines[-4:-1], list(overlay.SIM_HELP))
        xr_lines = overlay.hud_lines(view(kind="xr", ray={"right": "Far"}))
        self.assertIn("right: pointing Far", xr_lines)
        self.assertFalse(any(line in overlay.SIM_HELP for line in xr_lines))


if __name__ == "__main__":
    unittest.main()


class BladeOverlayTests(unittest.TestCase):
    def test_blade_outline_and_side_ticks(self):
        shape = {"origin": (0.0, 0.0, 0.0), "forward": (0.0, 1.0, 0.0), "up": (0.0, 0.0, 1.0),
                 "side": (1.0, 0.0, 0.0), "length": 1.0, "half_height": 0.2}
        coords = overlay.blade_lines(shape)
        self.assertEqual(len(coords), 8 + 2 * len(overlay.TICKS))
        self.assertIn((0.0, 1.0, 0.2), coords)
        tick_start, tick_end = coords[8], coords[9]
        self.assertGreater(tick_end[0], tick_start[0])


class CutPlaneTests(unittest.TestCase):
    def test_section_and_affected_part_of_a_box(self):
        from vrmodeler.core import cutplane
        corners = [(-0.5, -0.5, -0.5), (-0.5, -0.5, 0.5), (-0.5, 0.5, 0.5), (-0.5, 0.5, -0.5),
                   (0.5, -0.5, -0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (0.5, 0.5, -0.5)]
        origin, normal = (0.2, -2.0, 0.0), (1.0, 0.0, 0.0)
        loop = cutplane.section(corners, origin, normal, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        self.assertEqual(len(loop), 4)
        self.assertTrue(all(abs(p[0] - 0.2) < 1e-12 for p in loop))
        for a, b in zip(loop, loop[1:] + loop[:1]):
            self.assertAlmostEqual(sum((x - y) ** 2 for x, y in zip(a, b)), 1.0)
        edges = cutplane.affected_edges(corners, origin, normal)
        self.assertEqual(len(edges), 16)
        self.assertTrue(all(p[0] >= 0.2 - 1e-12 for p in edges))
        self.assertEqual(cutplane.section(corners, (2.0, 0.0, 0.0), normal, (0, 1, 0), (0, 0, 1)), [])
        self.assertEqual(cutplane.affected_edges(corners, (2.0, 0.0, 0.0), normal), [])
