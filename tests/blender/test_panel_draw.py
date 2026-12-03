import unittest

from bl import bpy

from vrmodeler.blender import panel_shapes, panel_text, theme, widgets
from vrmodeler.core import frame_layout, silhouette
from vrmodeler.core.panel import TILE, TILE1, Item
from vrmodeler.core.toolstate import MODE_TABS

STATE = {"mode": "SCULPT", "tool": "brush", "brush": "Draw", "radius": 0.04, "strength": 0.5,
         "direction": "ADD", "mirror": (False, False, False), "can_edit": True, "page": "Brushes",
         "tabs": MODE_TABS["SCULPT"], "voxel": 0.005, "voxel_faces": 1000.0}


def data(**extra):
    built = frame_layout.layout(dict(STATE, **extra))
    return {"items": built.items, "regions": built.regions, "border": built.border,
            "accent": built.accent, "hover": None}


class ShapeTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        theme.reset()
        self.palette = theme.colors()

    def test_the_border_is_filled_without_gaps_and_stroked_in_the_accent_colour(self):
        found = data()
        shapes = panel_shapes.body(found, self.palette, "SCULPT")
        fill, edge = shapes[0], shapes[1]
        self.assertEqual(fill[1], self.palette["regions"]["panel"])
        self.assertEqual(edge[1], widgets.ACCENT["SCULPT"][0])
        flat = fill[0]
        area = sum(abs(silhouette.area(flat[i:i + 3])) for i in range(0, len(flat), 3))
        self.assertAlmostEqual(area, abs(silhouette.area(list(found["border"]))), places=7)
        self.assertEqual(len(edge[0]) % 3, 0)

    def test_every_card_is_a_rounded_shape_in_the_card_colour(self):
        found = data()
        shapes = panel_shapes.body(found, self.palette, "OBJECT")
        cards = [name for name, _ in found["regions"] if name == "card"]
        coloured = [s for s in shapes[2:] if s[1] == self.palette["regions"]["card"]]
        self.assertEqual(len(coloured), len(cards))
        self.assertEqual(len(cards), 3)

    def test_the_fill_is_remembered_for_the_same_border(self):
        found = data()
        self.assertIs(panel_shapes.fill(found["border"]), panel_shapes.fill(found["border"]))

    def test_without_a_border_the_body_rectangle_is_the_fallback(self):
        found = data()
        found["border"] = ()
        shapes = panel_shapes.body(found, self.palette, "EDIT")
        self.assertEqual(shapes[0][1], self.palette["regions"]["panel"])
        self.assertEqual(len(shapes[0][0]), 6)

    def test_the_back_of_the_panel_is_one_darker_shape(self):
        shapes = panel_shapes.back(data(), self.palette)
        self.assertEqual(len(shapes), 1)
        self.assertLess(shapes[0][1][0], self.palette["regions"]["panel"][0])


class TextTests(unittest.TestCase):
    def tile(self, lines, height, label="Flatten/Contrast", width=0.0457):
        return Item("brush:x", label, (0.0, -height, width, 0.0), "tile", lines=lines)

    def test_the_tile_gives_the_label_the_room_of_its_lines(self):
        one = panel_text.tile_parts(self.tile(1, TILE1))
        two = panel_text.tile_parts(self.tile(2, TILE))
        self.assertAlmostEqual(one[1][3] - one[1][1], panel_text.TILE_PAD + 0.0084)
        self.assertGreater(two[1][3] - two[1][1], one[1][3] - one[1][1])
        for icon, label in (one, two):
            self.assertGreaterEqual(icon[1], label[3] - 1e-9)

    def test_a_long_name_breaks_in_two_lines_and_a_short_one_does_not(self):
        long = panel_text.texts(self.tile(2, TILE), (1, 1, 1, 1), "center")
        short = panel_text.texts(self.tile(2, TILE, "Draw"), (1, 1, 1, 1), "center")
        self.assertEqual([t[0] for t in long], ["Flatten/", "Contrast"])
        self.assertEqual([t[0] for t in short], ["Draw"])
        self.assertGreater(long[0][1][1], long[1][1][1])
        zone = panel_text.label_rect(self.tile(2, TILE))
        self.assertAlmostEqual(short[0][1][1], zone[1])
        self.assertAlmostEqual(short[0][1][3], zone[3])

    def test_a_tile_with_one_line_never_breaks(self):
        parts = panel_text.texts(self.tile(1, TILE1, "Line Project", 0.03), (1, 1, 1, 1), "center")
        self.assertEqual(len(parts), 1)

    def test_a_title_is_small_and_a_big_tab_has_only_an_icon_square(self):
        title = Item("title:Tool", "Tool", (0.0, -0.01, 0.1, 0.0), "title")
        self.assertEqual(panel_text.texts(title, (1, 1, 1, 1), "left")[0][3],
                         panel_text.TITLE_HEIGHT)
        tab = Item("mode:EDIT", "Edit", (0.0, -0.042, 0.044, 0.0), "bigtab")
        icon = panel_text.icon_rect(tab)
        self.assertAlmostEqual(icon[2] - icon[0], icon[3] - icon[1])
        self.assertLess(icon[3] - icon[1], 0.042)
        self.assertGreater(icon[3] - icon[1], 0.025)


if __name__ == "__main__":
    unittest.main()
