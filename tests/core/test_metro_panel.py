import unittest

from test_interface import UiSession, overlapping

from vrmodeler.core import frame_layout, metro_spec, panel
from vrmodeler.core.toolstate import METRO


class MetroPanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"

    def pick(self):
        self.step()
        self.click("tool:metro")
        self.step()

    def ruler(self, length):
        self.session.tool_state.rulers.append({"a": (0.0, 0.0, 0.0), "b": (length, 0.0, 0.0)})

    def test_the_tool_has_a_tile_after_deform_and_the_row_stays_full_at_four(self):
        self.step()
        self.step()
        items = self.items()
        self.assertEqual(items["tool:metro"].label, "Metro")
        self.assertEqual(items["tool:metro"].icon, ("tool", "metro"))
        row = [items["tool:" + k].rect for k in ("line_mask", "knife", "deform", "metro")]
        self.assertEqual(len({round(r[1], 6) for r in row}), 1)
        self.assertLess(row[0][0], row[1][0])
        self.assertLess(row[2][0], row[3][0])

    def test_clicking_the_tile_chooses_the_tool_and_shows_the_hint(self):
        self.pick()
        self.assertEqual(self.session.tool_state.tool, METRO)
        self.assertEqual(self.items()["hint"].label, metro_spec.HINT)

    def test_with_no_rulers_the_buttons_are_off_and_nothing_is_said_about_the_last(self):
        self.pick()
        items = self.items()
        self.assertFalse(items["metroback"].enabled)
        self.assertFalse(items["metroclear"].enabled)
        self.assertEqual(items["metroclear"].label, "Clear all (0)")
        self.assertNotIn("ruler-last", items)

    def test_the_last_length_and_the_count_are_shown(self):
        self.ruler(0.05)
        self.ruler(0.123)
        self.pick()
        items = self.items()
        self.assertEqual(items["ruler-last"].label, "Last: 12.3 cm")
        self.assertEqual(items["metroclear"].label, "Clear all (2)")
        self.assertTrue(items["metroback"].enabled)

    def test_remove_last_takes_one_away_and_clear_all_empties(self):
        self.ruler(0.05)
        self.ruler(0.123)
        self.pick()
        self.click("metroback")
        self.assertEqual(len(self.session.tool_state.rulers), 1)
        self.step()
        self.assertEqual(self.items()["ruler-last"].label, "Last: 5.0 cm")
        self.click("metroclear")
        self.assertEqual(self.session.tool_state.rulers, [])
        self.step()
        self.assertFalse(self.items()["metroclear"].enabled)
        self.assertEqual(self.scene.undo_steps, [])

    def test_the_page_fits_with_and_without_rulers(self):
        for count in (0, 3):
            state = {"mode": "SCULPT", "page": "Brushes", "tabs": ("Brushes", "Mask"), "tool": "metro",
                     "radius": 0.05, "strength": 0.5, "rulers": count,
                     "ruler_list": [{"a": (0.0, 0.0, 0.0), "b": (0.1, 0.0, 0.0)}] * count,
                     "stabilizer": 0.02, "mirror": (False, False, False)}
            built = frame_layout.layout(state)
            self.assertIsNone(overlapping(built.items), count)
            self.assertTrue(all(-panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                                for i in built.items), count)


if __name__ == "__main__":
    unittest.main()
