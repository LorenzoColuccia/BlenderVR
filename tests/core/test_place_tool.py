import unittest

import fakes
from test_interface import UiSession

from vrmodeler.core import mathx, modelpage, place_tool
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry

DOWN = mathx.q_look((0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0))
LEVEL = mathx.q_look((0.0, 1.0, 0.0), up=(0.0, 0.0, 1.0))


class PlacePanelTests(UiSession):
    def test_the_shapes_are_icons_without_names_in_one_row(self):
        self.step()
        tiles = [self.items()["prim:" + key] for key, _ in modelpage.PRIMITIVES]
        self.assertEqual([tile.icon for tile in tiles],
                         [("prim", key) for key, _ in modelpage.PRIMITIVES])
        self.assertTrue(all(tile.label == "" and tile.kind == "tile" for tile in tiles))
        self.assertEqual(len({tile.rect[1] for tile in tiles}), 1)
        self.assertFalse(any(key.startswith("add:") for key in self.items()))
        self.assertNotIn("primsign:add", self.items())

    def test_pressing_a_shape_chooses_it_and_shows_the_add_subtract_box(self):
        self.step()
        self.click("prim:cube")
        self.assertEqual(self.session.tool_state.place, "cube")
        items = self.items()
        self.assertTrue(items["prim:cube"].on)
        self.assertEqual((items["primsign:add"].label, items["primsign:subtract"].label),
                         ("Add", "Subtract"))
        self.assertTrue(items["primsign:add"].on)
        self.assertFalse(items["primsign:subtract"].on)

    def test_subtract_can_be_chosen_and_another_shape_replaces_the_first(self):
        self.step()
        self.click("prim:cube")
        self.click("primsign:subtract")
        self.assertEqual(self.session.tool_state.place_sign, "subtract")
        self.assertEqual(self.scene.placements, [])
        self.assertTrue(self.items()["primsign:subtract"].on)
        self.click("prim:cone")
        self.assertEqual(self.session.tool_state.place, "cone")
        self.assertEqual(self.session.tool_state.place_sign, "subtract")

    def test_pressing_the_same_shape_again_lets_it_go(self):
        self.step()
        self.click("prim:torus")
        self.click("prim:torus")
        self.assertIsNone(self.session.tool_state.place)
        self.assertNotIn("primsign:add", self.items())

    def test_the_note_of_the_last_placement_is_shown(self):
        self.step()
        self.click("prim:cube")
        self.session.tool_state.place_note = "Nothing to subtract here"
        self.step()
        self.assertEqual(self.items()["pnote"].label, "Nothing to subtract here")

    def test_leaving_object_mode_lets_the_shape_go(self):
        self.step()
        self.click("prim:cube")
        self.scene.sculpt_object = "Blob"
        self.step()
        self.assertIsNone(self.session.tool_state.place)


class PlaceGhostTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 0.0, 0.0), radius=1.0)
        self.session = Session(self.scene)
        self.session.tool_state.place = "cube"
        self.t = 0

    def hand(self, trigger=0.0, rot=LEVEL, stick=(0.0, 0.0)):
        return fakes.hand_at((0.3, 0.0, 1.0), rot=rot, trigger=trigger, stick=stick)

    def step(self, **kwargs):
        self.t += 1
        self.session.step(fakes.frame(self.t, right=self.hand(**kwargs)))
        return self.session.view()["places"]

    def test_the_ghost_is_anchored_to_the_right_hand_in_front_of_it(self):
        found = self.step()
        self.assertEqual([item["side"] for item in found], ["right"])
        item = found[0]
        self.assertEqual((item["kind"], item["sign"], item["state"]), ("cube", "add", "ready"))
        for got, want in zip(item["center"], (0.3, place_tool.REACH, 1.0)):
            self.assertAlmostEqual(got, want, places=5)
        self.assertAlmostEqual(item["size"], 2.0 * self.session.sculpt.world_radius())

    def test_the_ghost_turns_with_the_hand_in_three_perpendicular_axes(self):
        for rot in (LEVEL, DOWN, mathx.q_look((1.0, 1.0, 0.5))):
            right, forward, up = self.step(rot=rot)[0]["axes"]
            for axis in (right, forward, up):
                self.assertAlmostEqual(mathx.length(axis), 1.0, places=5)
            self.assertAlmostEqual(mathx.dot(right, forward), 0.0, places=5)
            self.assertAlmostEqual(mathx.dot(forward, up), 0.0, places=5)
        right, forward, up = self.step(rot=LEVEL)[0]["axes"]
        for got, want in zip((right, forward, up), ((1, 0, 0), (0, 1, 0), (0, 0, 1))):
            for a, b in zip(got, want):
                self.assertAlmostEqual(a, b, places=5)

    def test_there_is_no_ghost_without_a_shape_or_outside_object_mode(self):
        self.session.tool_state.place = None
        self.assertEqual(self.step(), [])
        self.session.tool_state.place = "cube"
        self.assertEqual(len(self.step()), 1)
        self.scene.sculpt_object = "Blob"
        self.assertEqual(self.step(), [])

    def test_the_right_stick_resizes_the_ghost(self):
        before = self.step()[0]["size"]
        for _ in range(10):
            found = self.step(stick=(0.0, 1.0))
        self.assertGreater(found[0]["size"], before)


class PlaceTriggerTests(PlaceGhostTests):
    def press(self):
        self.step(trigger=1.0)
        return self.step()

    def test_the_trigger_places_the_shape_where_the_ghost_is(self):
        ghost = self.step()[0]
        self.press()
        self.assertEqual(len(self.scene.placements), 1)
        kind, sign, center, axes, size = self.scene.placements[0]
        self.assertEqual((kind, sign), ("cube", "add"))
        self.assertEqual((center, axes), (ghost["center"], ghost["axes"]))
        self.assertAlmostEqual(size, ghost["size"])
        self.assertEqual(self.session.undo_log.last(), Entry("place", 1))

    def test_subtract_goes_to_the_scene_as_subtract(self):
        self.session.tool_state.place = "cone"
        self.session.tool_state.place_sign = "subtract"
        self.press()
        self.assertEqual(self.scene.placements[0][:2], ("cone", "subtract"))

    def test_one_press_is_one_placement_and_holding_does_nothing_more(self):
        self.step(trigger=1.0)
        self.step(trigger=1.0)
        self.step(trigger=1.0)
        self.step()
        self.assertEqual(len(self.scene.placements), 1)

    def test_a_failure_says_why_and_adds_nothing_to_the_undo_log(self):
        self.scene.place_result = (False, "Nothing to subtract here", 0)
        self.press()
        self.assertEqual(self.session.tool_state.place_note, "Nothing to subtract here")
        self.assertIsNone(self.session.undo_log.last())
        self.assertEqual(self.session.place.failed, 1)

    def test_a_success_clears_the_note_and_flashes_the_ghost_for_a_moment(self):
        self.session.tool_state.place_note = "old"
        self.step(trigger=1.0)
        self.assertIsNone(self.session.tool_state.place_note)
        self.assertEqual(self.session.view()["places"][0]["state"], "placed")
        for _ in range(int(place_tool.FLASH * 1.0) + 2):
            self.t += 10
            found = self.step()
        self.assertEqual(found[0]["state"], "ready")

    def test_the_trigger_is_taken_by_the_shape_and_not_passed_on(self):
        self.t += 1
        events = self.session.step(fakes.frame(self.t, right=self.hand(trigger=1.0)))
        self.assertFalse([e for e in events if e.button == "trigger"])

    def test_nothing_is_placed_when_no_shape_is_chosen(self):
        self.session.tool_state.place = None
        self.press()
        self.assertEqual(self.scene.placements, [])


if __name__ == "__main__":
    unittest.main()
