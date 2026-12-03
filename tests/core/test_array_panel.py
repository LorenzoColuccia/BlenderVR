import unittest

from test_interface import UiSession, overlapping

from vrmodeler.core import array_actions, array_spec, frame_layout, panel
from vrmodeler.core.undolog import Entry

SLIDERS = ("arr:count", "arr:spacing", "arr:angle", "arr:radius")


def begun(mode, **values):
    return dict(array_spec.clean(dict(values, mode=mode)), size=0.5)


class ArrayPanelTests(UiSession):
    def keys(self):
        return {k for k in self.items() if k.startswith("arr:")}

    def test_without_an_array_the_card_offers_only_the_two_modes(self):
        self.step()
        items = self.items()
        self.assertEqual(self.keys(), {"arr:LINEAR", "arr:CIRCULAR"})
        self.assertEqual([items[k].label for k in ("arr:LINEAR", "arr:CIRCULAR")], ["Linear", "Circular"])
        self.assertFalse(items["arr:LINEAR"].on or items["arr:CIRCULAR"].on)
        self.assertTrue(items["arr:LINEAR"].enabled and items["arr:CIRCULAR"].enabled)

    def test_a_mode_button_starts_the_array_with_one_undo_entry(self):
        self.step()
        self.click("arr:CIRCULAR")
        self.assertEqual(self.scene.array_calls, [("start", "CIRCULAR")])
        self.assertEqual(self.scene.undo_steps, ["Array Circular"])
        self.assertEqual(self.session.undo_log.last(), Entry("object", 1))
        self.step()
        self.assertTrue(self.items()["arr:CIRCULAR"].on)
        self.assertEqual(self.items()["array-note"].label, "Array Linear: 3 copies")

    def test_a_linear_array_shows_count_and_spacing_and_the_axis_row(self):
        self.scene.array = begun("LINEAR", count=5, spacing=2.0)
        self.step()
        items = self.items()
        self.assertEqual(self.keys() & set(SLIDERS), {"arr:count", "arr:spacing"})
        self.assertEqual((items["arr:count"].label, items["arr:spacing"].label),
                         ("Count 5", "Spacing 2.00x"))
        self.assertAlmostEqual(items["arr:count"].value, 3.0 / 22.0)
        self.assertEqual([items[f"arr:axis:{i}"].on for i in range(3)], [True, False, False])
        self.assertEqual([items[k].label for k in ("arr:apply", "arr:remove", "arr:flip")],
                         ["Apply", "Remove", "Flip"])

    def test_a_circular_array_shows_count_angle_and_radius(self):
        self.scene.array = begun("CIRCULAR", count=8, angle=270, radius=0.25, axis=2, sign=-1)
        self.step()
        items = self.items()
        self.assertEqual(self.keys() & set(SLIDERS), {"arr:count", "arr:angle", "arr:radius"})
        self.assertEqual((items["arr:angle"].label, items["arr:radius"].label),
                         ("Angle 270 deg", "Radius 25.0 cm"))
        self.assertAlmostEqual(items["arr:radius"].value, 0.25 / 2.0)
        self.assertEqual([items[f"arr:axis:{i}"].on for i in range(3)], [False, False, True])
        self.assertTrue(items["arr:flip"].on)

    def test_dragging_a_slider_changes_the_array_live_and_logs_one_step(self):
        self.scene.array = begun("LINEAR")
        self.step()
        self.click("arr:count", 0.98)
        sets = {c for c in self.scene.array_calls if c[0] == "set"}
        self.assertEqual(sets, {("set", "count", 24)})
        self.assertEqual(self.scene.undo_steps, ["Array"])
        self.assertEqual(self.session.undo_log.last(), Entry("object", 1))

    def test_a_slider_press_that_changes_nothing_costs_no_undo_step(self):
        self.scene.array = begun("LINEAR", count=24)
        self.step()
        self.click("arr:count", 0.98)
        self.assertEqual(self.scene.undo_steps, [])
        self.assertIsNone(self.session.undo_log.last())

    def test_the_radius_slider_uses_the_size_of_the_object(self):
        self.scene.array = begun("CIRCULAR")
        self.step()
        self.click("arr:radius", 0.98)
        self.assertIn(("set", "radius", 1.96), self.scene.array_calls)

    def test_axis_and_flip_buttons_each_take_one_undo_step(self):
        self.scene.array = begun("LINEAR")
        self.step()
        self.click("arr:axis:2")
        self.step()
        self.click("arr:flip")
        self.assertEqual(self.scene.array_calls[-2:], [("set", "axis", 2), ("set", "sign", -1)])
        self.assertEqual(self.scene.undo_steps, ["Array Axis", "Array Direction"])

    def test_apply_and_remove_end_the_array(self):
        self.scene.array = begun("LINEAR")
        self.step()
        self.click("arr:apply")
        self.step()
        self.assertEqual(self.keys(), {"arr:LINEAR", "arr:CIRCULAR"})
        self.assertEqual(self.items()["array-note"].label, "Array applied")
        self.assertEqual(self.scene.undo_steps, ["Apply Array"])

    def test_a_refusal_is_shown_and_costs_no_undo_step(self):
        self.scene.array_result = (False, "Select a mesh object")
        self.step()
        self.click("arr:LINEAR")
        self.assertEqual(self.scene.undo_steps, [])
        self.assertIsNone(self.session.undo_log.last())
        self.step()
        self.assertEqual(self.items()["array-note"].label, "Select a mesh object")

    def test_the_buttons_do_nothing_outside_object_mode(self):
        self.scene.sculpt_object = "Blob"
        self.step()
        array_actions.on_array(self.session.menu, "LINEAR", None)
        self.assertEqual(self.scene.array_calls, [])
        self.assertEqual(self.session.menu.tools.array_note, array_actions.NEED_OBJECT)
        self.assertEqual(self.scene.undo_steps, [])

    def test_the_buttons_are_off_without_a_mesh(self):
        state = {"mode": "OBJECT", "can_edit": False, "page": "Object", "tabs": ("Object",)}
        items = {i.key: i for i in frame_layout.layout(state).items}
        self.assertFalse(items["arr:LINEAR"].enabled or items["arr:CIRCULAR"].enabled)

    def test_every_variant_of_the_page_fits_without_overlaps(self):
        for info in (None, begun("LINEAR"), begun("CIRCULAR", sign=-1)):
            state = {"mode": "OBJECT", "can_edit": True, "page": "Object", "tabs": ("Object",),
                     "array": info, "array_note": "Array Circular: 12 copies in a long ring"}
            built = frame_layout.layout(state)
            self.assertIsNone(overlapping(built.items))
            self.assertTrue(all(-built.height <= i.rect[1] and i.rect[3] <= 0.0 and
                                -panel.WIDTH / 2.0 <= i.rect[0] and i.rect[2] <= panel.WIDTH / 2.0
                                for i in built.items))


if __name__ == "__main__":
    unittest.main()
