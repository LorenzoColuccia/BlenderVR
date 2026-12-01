import unittest

import fakes
from vrmodeler.core import overlay
from vrmodeler.core.perf import FrameStats


def view(kind="sim", held=None, hover=None, errors=0, progress=None):
    return {
        "frame": fakes.frame(0, right=fakes.hand_at((0.0, 0.0, 0.0))),
        "held": held or {},
        "hover": hover or {},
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
        color, coords = out[0]
        self.assertEqual(color, overlay.COLORS["idle"])
        self.assertEqual(len(coords), 8)
        self.assertEqual(coords[1], (0.0, 0.0, -overlay.RAY_LENGTH))

    def test_state_colors(self):
        self.assertEqual(overlay.segments(view(hover={"right": "Cube"}))[0][0],
                         overlay.COLORS["hover"])
        self.assertEqual(overlay.segments(view(held={"right": "Cube"}))[0][0],
                         overlay.COLORS["held"])

    def test_hud_lines(self):
        lines = overlay.hud_lines(view(held={"right": "Cube"}, errors=2, progress=0.5))
        self.assertIn("right: held Cube", lines)
        self.assertTrue(any(line.startswith("errors: 2") for line in lines))
        self.assertIn("replay 50%", lines)
        self.assertEqual(lines[-4:-1], list(overlay.SIM_HELP))
        xr_lines = overlay.hud_lines(view(kind="xr"))
        self.assertFalse(any(line in overlay.SIM_HELP for line in xr_lines))


if __name__ == "__main__":
    unittest.main()
