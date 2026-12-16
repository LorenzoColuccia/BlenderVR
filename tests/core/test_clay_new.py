import unittest
from unittest import mock

import fakes
from test_clay_tool import pen
from test_interface import UiSession, overlapping

from vrmodeler.core import frame_layout, panel, shortcuts
from vrmodeler.core.quickmode import INVERT
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import SHAPE, ToolState
from vrmodeler.core.undolog import Entry


class ShortcutMigrationTests(unittest.TestCase):
    def test_old_preferences_that_still_have_undo_on_left_x_get_the_invert_button(self):
        old = shortcuts.Preferences({"shortcuts": {"left:a": "undo"}, "menu_hold": True})
        self.assertEqual(old.shortcuts["left:a"], INVERT)

    def test_a_choice_made_after_that_is_kept(self):
        kept = shortcuts.Preferences({"shortcuts": {"left:a": "undo"}, "clay_keys": True})
        self.assertEqual(kept.shortcuts["left:a"], "undo")
        other = shortcuts.Preferences({"shortcuts": {"left:a": "next_tool"}})
        self.assertEqual(other.shortcuts["left:a"], "next_tool")

    def test_saving_marks_the_preferences_as_migrated(self):
        self.assertTrue(shortcuts.Preferences({}).to_dict()["clay_keys"])


class FromNothingTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.session = Session(self.scene)
        self.tools = self.session.tool_state

    def step(self, t, right=None):
        return self.session.step(fakes.frame(t, right=right))

    def draw(self, t=1):
        self.step(t, pen(0.0))
        self.step(t + 1, pen(0.0, trigger=0.9))
        self.step(t + 2, pen(0.05, trigger=0.9))
        self.step(t + 3, pen(0.05))

    def test_without_the_new_clay_button_nothing_is_drawn(self):
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["shapes"], [])
        self.draw()
        self.assertEqual((self.scene.clays, self.scene.shapes), ([], []))

    def test_new_clay_arms_the_tool_in_object_mode_and_shows_a_green_ghost(self):
        self.tools.clay_new = True
        self.step(0, pen(0.0))
        item = self.session.view()["shapes"][0]
        self.assertEqual((item["state"], item["sign"]), ("ready", "add"))

    def test_the_first_stroke_creates_the_object_and_hands_over_to_clay(self):
        self.tools.clay_new = True
        self.draw()
        self.assertEqual(len(self.scene.clays), 1)
        shape, radius, uniform = self.scene.clays[0]
        self.assertEqual((radius, uniform), (self.session.sculpt.radius, False))
        self.assertGreater(len(shape["faces"]), 0)
        self.assertEqual((len(self.scene.shapes), self.scene.commits, self.scene.remeshes), (1, 1, 1))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 5))
        self.assertEqual((self.tools.tool, self.tools.clay_new), (SHAPE, False))
        self.assertEqual(self.tools.last["SCULPT"], SHAPE)

    def test_invert_does_not_try_to_subtract_from_nothing(self):
        self.tools.clay_new = True
        self.session.quick.hold("left:a", INVERT, True)
        self.step(0, pen(0.0))
        self.assertEqual(self.session.view()["shapes"][0]["sign"], "add")

    def test_a_refused_creation_keeps_the_tool_armed_and_says_why(self):
        self.scene.clay_result = (False, "Clay failed", 0)
        self.tools.clay_new = True
        self.draw()
        self.assertTrue(self.tools.clay_new)
        self.assertEqual(self.tools.note, "Clay failed")
        self.assertIsNone(self.session.undo_log.last())

    def test_the_time_spent_creating_the_object_does_not_slow_the_chunks_after_it(self):
        self.tools.clay_new = True
        ticks = iter(range(0, 1000, 5))
        with mock.patch("vrmodeler.core.shape_tool.time.perf_counter", lambda: next(ticks)):
            self.step(0, pen(0.0))
            self.step(1, pen(0.0, trigger=0.9))
        self.assertEqual(self.session.shape.stroke["flow"].cost, 0.0)

    def test_changing_mode_disarms_new_clay(self):
        tools = ToolState()
        tools.clay_new = True
        tools.sync("SCULPT")
        self.assertFalse(tools.clay_new)

    def test_enter_clay_makes_clay_the_tool_sculpt_mode_opens_with(self):
        tools = ToolState()
        tools.clay_new = True
        tools.enter_clay()
        tools.sync("SCULPT")
        self.assertEqual((tools.tool, tools.clay_new), (SHAPE, False))


class ObjectPageTests(UiSession):
    def test_the_add_mesh_card_has_a_new_clay_toggle_with_radius_and_shape_controls(self):
        self.step()
        items = self.items()
        self.assertFalse(items["clay:new"].on)
        self.assertNotIn("shape:cube", items)
        self.click("clay:new")
        self.step()
        items = self.items()
        self.assertTrue(items["clay:new"].on)
        for key in ("radius", "shape:sphere", "shape:cube", "chint"):
            self.assertIn(key, items)
        self.assertNotIn("sign:add", items)

    def test_new_clay_and_the_primitive_placer_exclude_each_other(self):
        tools = self.session.tool_state
        self.step()
        self.click("clay:new")
        self.step()
        self.click("prim:cube")
        self.assertEqual((tools.place, tools.clay_new), ("cube", False))
        self.step()
        self.click("clay:new")
        self.assertEqual((tools.place, tools.clay_new), (None, True))

    def test_the_object_page_with_new_clay_open_fits_the_panel_without_overlaps(self):
        for shape in ("sphere", "cube"):
            state = {"mode": "OBJECT", "can_edit": True, "tool": "brush", "page": "Object",
                     "tabs": ("Object",), "clay_new": True, "shape": shape, "radius": 0.05,
                     "note": "Clay failed", "place": None, "mirror": None}
            built = frame_layout.layout(state)
            self.assertIsNone(overlapping(built.items))
            for item in built.items:
                self.assertTrue(-panel.WIDTH / 2.0 <= item.rect[0] < item.rect[2] <= panel.WIDTH / 2.0)
                self.assertTrue(-built.height <= item.rect[1] < item.rect[3] <= 0.0, item.key)

    def test_a_refusal_note_shows_under_the_toggle(self):
        self.step()
        self.click("clay:new")
        self.session.tool_state.note = "Clay failed"
        self.step()
        self.assertEqual(self.items()["cnote"].label, "Clay failed")


if __name__ == "__main__":
    unittest.main()
