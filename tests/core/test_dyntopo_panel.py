import unittest

from test_interface import UiSession, overlapping

from vrmodeler.core import dyntopo_spec, frame_layout, panel

EDGE = {"on": False, "method": "CONSTANT", "edge": 0.005, "percent": 25.0, "faces": 12000.0}
BRUSH = dict(EDGE, method="BRUSH")


class SpecTests(unittest.TestCase):
    def test_the_sliders_go_through_their_whole_range_on_a_log_scale(self):
        for unit in (0.0, 0.25, 0.5, 1.0):
            self.assertAlmostEqual(dyntopo_spec.edge_unit(dyntopo_spec.unit_edge(unit)), unit)
            self.assertAlmostEqual(dyntopo_spec.percent_unit(dyntopo_spec.unit_percent(unit)), unit)
        self.assertAlmostEqual(dyntopo_spec.unit_edge(0.0), 0.0005)
        self.assertAlmostEqual(dyntopo_spec.unit_edge(1.0), 0.1)
        self.assertAlmostEqual(dyntopo_spec.unit_percent(0.0), 0.5)
        self.assertAlmostEqual(dyntopo_spec.unit_percent(1.0), 100.0)

    def test_values_out_of_range_are_held_inside_the_slider(self):
        self.assertEqual(dyntopo_spec.edge_unit(5.0), 1.0)
        self.assertEqual(dyntopo_spec.edge_unit(1e-9), 0.0)
        self.assertEqual(dyntopo_spec.percent_unit(0.0001), 0.0)
        self.assertEqual(dyntopo_spec.unit_edge(7.0), dyntopo_spec.EDGE_MAX)

    def test_the_labels_say_the_length_and_the_faces_it_would_make(self):
        self.assertEqual(dyntopo_spec.edge_label(0.005, 12000.0), "Edge 5.0 mm  ~12k faces")
        self.assertEqual(dyntopo_spec.edge_label(0.025, None), "Edge 2.5 cm")
        self.assertEqual(dyntopo_spec.percent_label(24.6), "Detail 25% of the brush")


class DyntopoPanelTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.sculpt_object = "Blob"
        self.scene.dyntopo = dict(EDGE)

    def open(self):
        self.step()
        self.step()

    def test_no_card_without_a_sculpt_object(self):
        self.scene.dyntopo = None
        self.open()
        self.assertNotIn("dyn:toggle", self.items())

    def test_the_card_shows_the_switch_the_two_methods_and_the_edge_slider(self):
        self.open()
        items = self.items()
        self.assertFalse(items["dyn:toggle"].on)
        self.assertTrue(items["dyn:CONSTANT"].on)
        self.assertFalse(items["dyn:BRUSH"].on)
        self.assertEqual(items["dynedge"].label, "Edge 5.0 mm  ~12k faces")
        self.assertAlmostEqual(items["dynedge"].value, dyntopo_spec.edge_unit(0.005))
        self.assertNotIn("dynpct", items)
        self.assertEqual(items["dyn-info"].label, dyntopo_spec.HINT)

    def test_the_brush_method_has_a_percentage_slider_instead(self):
        self.scene.dyntopo = dict(BRUSH, percent=40.0)
        self.open()
        items = self.items()
        self.assertTrue(items["dyn:BRUSH"].on)
        self.assertEqual(items["dynpct"].label, "Detail 40% of the brush")
        self.assertNotIn("dynedge", items)

    def test_a_method_that_is_neither_has_no_button_lit_and_the_edge_slider(self):
        self.scene.dyntopo = dict(EDGE, method="RELATIVE", faces=None)
        self.open()
        items = self.items()
        self.assertFalse(items["dyn:CONSTANT"].on or items["dyn:BRUSH"].on)
        self.assertEqual(items["dynedge"].label, "Edge 5.0 mm")

    def test_the_switch_asks_the_scene_and_leaves_one_undo_entry(self):
        self.open()
        self.click("dyn:toggle")
        self.assertEqual(self.scene.dyntopo_calls, [("toggle",)])
        entry = self.session.undo_log.last()
        self.assertEqual((entry.kind, entry.steps), ("dyntopo", 1))
        self.step()
        self.assertTrue(self.items()["dyn:toggle"].on)

    def test_a_refusal_shows_its_reason_and_costs_no_undo_entry(self):
        self.scene.dyntopo_result = (False, "Not with Multires levels", 0)
        self.open()
        self.click("dyn:toggle")
        self.step()
        self.assertEqual(self.items()["dyn-info"].label, "Not with Multires levels")
        self.assertIsNone(self.session.undo_log.last())

    def test_choosing_a_method_changes_it_without_an_undo_entry(self):
        self.open()
        self.click("dyn:BRUSH")
        self.assertEqual(self.scene.dyntopo_calls, [("method", "BRUSH")])
        self.assertIsNone(self.session.undo_log.last())
        self.step()
        self.assertIn("dynpct", self.items())

    def test_the_sliders_set_a_length_in_metres_and_a_percentage(self):
        self.open()
        self.click("dynedge", 0.5)
        name, edge = self.scene.dyntopo_calls[-1]
        self.assertEqual(name, "edge")
        self.assertAlmostEqual(edge, dyntopo_spec.unit_edge(0.5), delta=0.0015)
        self.scene.dyntopo = dict(BRUSH)
        self.step()
        self.click("dynpct", 0.5)
        name, percent = self.scene.dyntopo_calls[-1]
        self.assertEqual(name, "percent")
        self.assertAlmostEqual(percent, dyntopo_spec.unit_percent(0.5), delta=3.0)

    def test_moving_a_slider_clears_an_old_reason(self):
        self.scene.dyntopo_result = (False, "Not with shape keys", 0)
        self.open()
        self.click("dyn:toggle")
        self.click("dynedge", 0.4)
        self.step()
        self.assertEqual(self.items()["dyn-info"].label, dyntopo_spec.HINT)

    def test_the_reason_goes_away_with_the_page(self):
        self.scene.dyntopo_result = (False, "Not with shape keys", 0)
        self.open()
        self.click("dyn:toggle")
        self.click("ptab:Settings")
        self.click("ptab:Settings")
        self.step()
        self.assertEqual(self.items()["dyn-info"].label, dyntopo_spec.HINT)

    def test_the_page_fits_with_all_four_cards(self):
        state = {"mode": "SCULPT", "page": "Brushes", "tabs": ("Brushes", "Mask"), "tool": "brush",
                 "radius": 0.05, "strength": 0.5, "stabilizer": 0.02, "mirror": (False, False, False),
                 "voxel": 0.01, "voxel_faces": 2000.0, "dyntopo": EDGE,
                 "multires": {"total": 2, "sculpt": 2, "view": 2, "faces": 5000, "next_faces": 20000},
                 "paint": {"color": (0.8, 0.2, 0.2), "show": False}}
        built = frame_layout.layout(state)
        self.assertIsNone(overlapping(built.items))
        self.assertTrue(all(-panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                            for i in built.items))


if __name__ == "__main__":
    unittest.main()
