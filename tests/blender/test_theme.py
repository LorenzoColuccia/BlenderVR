import unittest

import numpy as np
from bl import bpy

from vrmodeler.blender import edit_shapes, theme, widgets
from vrmodeler.core.panel import Item


class ThemeTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        theme.reset()

    def test_theme_and_widgets(self):
        theme.reset()
        palette = theme.colors()
        self.assertEqual(len(palette["widgets"]["wcol_regular"]["inner"]), 4)
        self.assertEqual(palette["regions"]["panel"][3], 1.0)
        self.assertEqual(palette["regions"]["card"][3], 1.0)
        on = Item("tool:move", "Move", (0.0, 0.0, 0.03, 0.03), "tile", on=True)
        shapes, color = widgets.widget(on, None, palette, "EDIT")
        ring, fill = widgets.ACCENT["EDIT"]
        self.assertEqual(shapes[0][1], ring)
        self.assertEqual(shapes[1][1], fill)
        eye = Item("mshow:0", "eye", (0.0, 0.0, 0.02, 0.02), "glyph", on=False)
        shapes, color = widgets.widget(eye, None, palette, "OBJECT")
        self.assertEqual(shapes, [])
        self.assertLess(color[3], 1.0)
        self.assertEqual(len(widgets.rounded((0, 0, 1, 1), 0.2)) % 3, 0)
        self.assertTrue(np.allclose(edit_shapes.colors(np.array([True, False]), (1, 0, 0, 1),
                                                       (0, 0, 0, 1))[0], (1, 0, 0, 1)))

    def test_every_mode_has_its_own_accent_for_the_lit_controls_and_the_slider_fill(self):
        palette = theme.colors()
        rect = (0.0, 0.0, 0.05, 0.024)
        lit, fills = set(), set()
        for mode, (ring, fill) in widgets.ACCENT.items():
            toggle = Item("t", "T", rect, "toggle", on=True)
            shapes, _ = widgets.widget(toggle, None, palette, mode)
            self.assertEqual((shapes[0][1], shapes[1][1]), (ring, fill))
            lit.add(ring)
            slider = Item("s", "S", rect, "slider", value=0.5)
            shapes, _ = widgets.widget(slider, None, palette, mode)
            self.assertEqual(shapes[-1][1], fill)
            fills.add(fill)
        self.assertEqual((len(lit), len(fills)), (3, 3))
        off = Item("t", "T", rect, "toggle", on=False)
        shapes, _ = widgets.widget(off, None, palette, "SCULPT")
        self.assertEqual(shapes[1][1], palette["widgets"]["wcol_toggle"]["inner"])

    def test_a_big_tab_is_drawn_by_the_outline_when_open_and_ringed_when_it_is_the_mode(self):
        palette = theme.colors()
        rect = (0.0, 0.0, 0.044, 0.042)
        merged = Item("mode:SCULPT", "Sculpt", rect, "bigtab", on=True, value=1.0)
        self.assertEqual(widgets.widget(merged, None, palette, "SCULPT")[0], [])
        ringed = Item("mode:SCULPT", "Sculpt", rect, "bigtab", on=True)
        shapes, _ = widgets.widget(ringed, None, palette, "SCULPT")
        self.assertEqual(shapes[0][1], widgets.ACCENT["SCULPT"][0])
        idle = Item("mode:EDIT", "Edit", rect, "bigtab")
        shapes, _ = widgets.widget(idle, None, palette, "SCULPT")
        self.assertEqual(len(shapes), 1)
        self.assertEqual(shapes[0][1], palette["regions"]["panel"])
        dim = Item("mode:EDIT", "Edit", rect, "bigtab", enabled=False)
        self.assertLess(widgets.widget(dim, None, palette, "SCULPT")[0][0][1][3], 1.0)

    def test_notes_are_dim_and_left_aligned_while_values_stay_centred(self):
        palette = theme.colors()
        rect = (0.0, 0.0, 0.05, 0.024)
        note = Item("in:right:a", "Right A", rect, "label")
        value = Item("pageinfo", "Page 1", rect, "label")
        self.assertEqual(widgets.align(note), "left")
        self.assertEqual(widgets.align(value), "center")
        self.assertEqual(widgets.widget(note, None, palette, "OBJECT")[1], widgets.DIM)
        self.assertIsNone(widgets.widget(value, None, palette, "OBJECT")[1])


if __name__ == "__main__":
    unittest.main()
