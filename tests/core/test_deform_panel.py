import unittest

from test_interface import UiSession, overlapping

from vrmodeler.core import deform_spec, frame_layout, panel
from vrmodeler.core.toolstate import DEFORM


class DeformPanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"

    def pick(self):
        self.step()
        self.click("tool:deform")

    def test_the_tool_has_a_tile_after_knife_and_the_row_wraps_in_fours(self):
        self.step()
        self.step()
        items = self.items()
        self.assertEqual(items["tool:deform"].label, "Deform")
        brush, mask, knife, deform = (items[k].rect for k in
                                      ("tool:brush", "tool:line_mask", "tool:knife", "tool:deform"))
        self.assertEqual(brush[1], items["tool:line_trim"].rect[1])
        self.assertLess(mask[1], brush[1])
        self.assertAlmostEqual(mask[0], brush[0])
        self.assertEqual((mask[1], knife[1]), (deform[1], deform[1]))
        self.assertGreater(deform[0], knife[0])
        self.assertEqual(items["tool:deform"].icon, ("tool", "deform"))

    def test_clicking_the_tile_chooses_the_tool(self):
        self.pick()
        self.assertEqual(self.session.tool_state.tool, DEFORM)
        self.step()
        self.assertTrue(self.items()["tool:deform"].on)

    def test_the_page_shows_radius_strength_and_a_hint_without_its_own_distance(self):
        self.pick()
        self.step()
        items = self.items()
        self.assertNotIn("deform_distance", items)
        self.assertEqual(items["deform_strength"].label, "Strength 1.00")
        self.assertTrue(items["radius"].label.startswith("Radius"))
        self.assertIn("hint", items)
        self.assertAlmostEqual(items["deform_strength"].value, 1.0)

    def test_a_rotation_toggle_is_on_by_default_and_flips_the_setting(self):
        self.pick()
        self.step()
        self.assertTrue(self.items()["deformrot"].on)
        self.click("deformrot")
        self.assertFalse(self.session.tool_state.deform_rotate)
        self.step()
        self.assertFalse(self.items()["deformrot"].on)
        self.click("deformrot")
        self.assertTrue(self.session.tool_state.deform_rotate)
        self.assertEqual(self.scene.undo_steps, [])

    def test_the_new_options_start_off_and_the_toggles_flip_them(self):
        self.pick()
        self.step()
        items = self.items()
        self.assertFalse(items["deformflow"].on)
        self.assertFalse(items["deformnormal"].on)
        self.assertEqual(items["deformfall"].label, "Falloff Smooth")
        self.click("deformflow")
        self.click("deformnormal")
        state = self.session.tool_state
        self.assertEqual((state.deform_continuous, state.deform_normal), (True, True))
        self.step()
        items = self.items()
        self.assertTrue(items["deformflow"].on)
        self.assertTrue(items["deformnormal"].on)
        self.assertEqual(self.scene.undo_steps, [])

    def test_the_falloff_button_cycles_through_the_curves_and_shows_the_name(self):
        self.pick()
        self.step()
        seen = []
        for _ in deform_spec.FALLOFF_KEYS:
            self.click("deformfall")
            self.step()
            seen.append(self.items()["deformfall"].label)
        self.assertEqual(seen, ["Falloff Linear", "Falloff Sharp", "Falloff Round", "Falloff Flat",
                                "Falloff Smooth"])
        self.assertEqual(self.session.tool_state.deform_falloff, "smooth")

    def test_the_slider_changes_the_strength(self):
        self.pick()
        self.step()
        self.click("deform_strength", 0.5)
        value = self.session.tool_state.deform_strength
        self.assertAlmostEqual(value, 0.525, delta=0.006)
        self.step()
        self.assertEqual(self.items()["deform_strength"].label, f"Strength {value:.2f}")

    def test_a_slider_drag_is_not_an_undo_step(self):
        self.pick()
        self.step()
        self.click("deform_strength", 0.5)
        self.assertEqual(self.scene.undo_steps, [])
        self.assertIsNone(self.session.undo_log.last())

    def test_the_other_tools_keep_their_pages(self):
        self.pick()
        self.step()
        self.click("tool:shape")
        self.step()
        self.assertIn("shape:sphere", self.items())
        self.assertNotIn("deform_distance", self.items())

    def test_every_sculpt_page_fits_with_the_new_row(self):
        for tool in ("brush", "shape", "knife", "deform"):
            state = {"mode": "SCULPT", "page": "Brushes", "tabs": ("Brushes", "Mask"), "tool": tool,
                     "radius": 0.05, "strength": 0.5, "brush_distance": 0.3,
                     "deform_strength": 1.0, "deform_continuous": True, "deform_normal": True,
                     "deform_falloff": "round", "stabilizer": 0.02, "mirror": (False, False, False)}
            built = frame_layout.layout(state)
            self.assertIsNone(overlapping(built.items), tool)
            self.assertTrue(all(-panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                                for i in built.items), tool)


class DeformSpecTests(unittest.TestCase):
    def test_the_slider_converts_both_ways_inside_its_limits(self):
        unit = deform_spec.to_unit("strength", 0.3)
        self.assertAlmostEqual(deform_spec.from_unit("strength", unit), 0.3, places=2)

    def test_the_ends_and_overshoots_are_clamped(self):
        self.assertEqual(deform_spec.from_unit("strength", 0.0), 0.05)
        self.assertEqual(deform_spec.from_unit("strength", 1.0), 1.0)
        self.assertEqual(deform_spec.clamp("strength", 5.0), 1.0)
        self.assertEqual(deform_spec.to_unit("strength", 0.0), 0.0)

    def test_labels_name_the_unit(self):
        self.assertEqual(deform_spec.text("strength", 0.5), "Strength 0.50")


if __name__ == "__main__":
    unittest.main()
