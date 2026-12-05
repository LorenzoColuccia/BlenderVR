import unittest

import fakes
from vrmodeler.core import overlay
from vrmodeler.core.perf import FrameStats


def view(kind="sim", held=None, near=None, ray=None, errors=0, progress=None,
         world=(), boxes=(), nav_scale=None, outline="corners"):
    return {
        "outline": outline,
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
        corners = overlay.segments(view(boxes=[("selected", scene.box("Cube"))]))[1][1]
        self.assertEqual(len(corners), 48)
        self.assertEqual(len(overlay.segments(view(boxes=[("selected", scene.box("Cube"))],
                                                   outline="off"))), 1)
        out = overlay.segments(view(boxes=[("selected", scene.box("Cube"))], outline="box"))
        color, coords, depth = out[1]
        self.assertEqual(color, overlay.COLORS["selected"])
        self.assertTrue(depth)
        self.assertEqual(len(coords), 24)
        for a, b in zip(coords[::2], coords[1::2]):
            self.assertEqual(sum(1 for i in range(3) if a[i] != b[i]), 1)

    def test_brush_is_a_ring_on_the_mesh_not_a_circle_in_space(self):
        v = view()
        v["brushes"] = [{"side": "right", "center": (1.0, 0.0, 0.0), "normal": (1.0, 1.0, 0.0),
                         "radius": 0.5, "state": "active"}]
        v["sculpt"] = {"radius_cm": 3.0, "strokes": 2, "dabs": 40, "failed": 1}
        self.assertEqual(overlay.brush_rings(v), [
            {"center": (1.0, 0.0, 0.0), "radius": 0.5, "state": "active",
             "color": overlay.RING_COLORS["active"]}])
        self.assertTrue(all(len(coords) != 2 * overlay.CIRCLE_SEGMENTS
                            for _, coords, _ in overlay.segments(v)))
        self.assertIn("sculpt: radius 3.0 cm  |  strokes 2  |  dabs 40  |  failed 1",
                      overlay.hud_lines(v))

    def test_ring_colors_follow_the_brush_state_and_a_miss_shows_nothing(self):
        def brush(state):
            return {"side": "right", "center": (0.0, 0.0, 0.0), "normal": (0.0, 0.0, 1.0),
                    "radius": 0.1, "state": state}
        v = view()
        v["brushes"] = [brush("ready"), brush("miss")]
        rings = overlay.brush_rings(v)
        self.assertEqual([ring["state"] for ring in rings], ["ready"])
        self.assertEqual(rings[0]["color"], overlay.RING_COLORS["ready"])
        self.assertNotEqual(overlay.RING_COLORS["ready"], overlay.RING_COLORS["active"])
        self.assertEqual(overlay.brush_rings(view()), [])
        v["brushes"] = [brush("miss")]
        self.assertEqual(overlay.brush_rings(v), [])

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




class BladeOverlayTests(unittest.TestCase):
    def test_blade_outline_and_side_ticks(self):
        shape = {"origin": (0.0, 0.0, 0.0), "forward": (0.0, 1.0, 0.0), "up": (0.0, 0.0, 1.0),
                 "normal": (1.0, 0.0, 0.0), "length": 1.0, "half_height": 0.2}
        coords = overlay.blade_lines(shape)
        self.assertEqual(len(coords), 8 + 2 * len(overlay.TICKS))
        self.assertIn((0.0, 1.0, 0.2), coords)
        tick_start, tick_end = coords[8], coords[9]
        self.assertGreater(tick_end[0], tick_start[0])


if __name__ == "__main__":
    unittest.main()
