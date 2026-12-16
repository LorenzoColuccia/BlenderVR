import unittest

import fakes
from test_interface import UiSession
from test_xform_tool import FRONT, LEVEL

from vrmodeler.core import commands, modelpage, origin_math, xform_tool
from vrmodeler.core.session import Session


class OriginMathTests(unittest.TestCase):
    def test_the_bounds_center_is_the_middle_of_the_box_not_the_mean_of_the_points(self):
        corners = [(0.0, 0.0, 0.0), (0.0, 0.0, 4.0), (1.0, 0.0, 0.0), (1.0, 2.0, 0.0), (9.0, 2.0, 4.0)]
        self.assertEqual(origin_math.bounds_center(corners), (4.5, 1.0, 2.0))

    def test_the_group_keeps_its_shape_and_its_mean_origin_lands_on_zero(self):
        rot = (1.0, 0.0, 0.0, 0.0)
        moved = origin_math.to_world([("A", ((1.0, 2.0, 3.0), rot)), ("B", ((3.0, 2.0, 5.0), rot))])
        self.assertEqual(moved, [("A", (-1.0, 0.0, -1.0), rot), ("B", (1.0, 0.0, 1.0), rot)])


class OriginCardTests(UiSession):
    def setUp(self):
        super().setUp()
        self.scene.add("Child", (0.0, 3.0, 2.0), radius=0.2)
        self.scene.selection = ["Blob", "Child"]

    def test_the_object_page_has_an_origin_card_with_two_buttons(self):
        self.step()
        items = self.items()
        self.assertTrue(items["org:geometry"].enabled and items["org:world"].enabled)
        self.assertIn("org:geometry", items)

    def test_to_geometry_sends_the_middle_of_each_box_and_makes_one_undo_step(self):
        self.step()
        self.click("org:geometry")
        sent = dict(self.scene.origin_calls[-1])
        self.assertEqual(sent["Blob"], (0.0, 2.0, 1.0))
        self.assertEqual(set(sent), {"Blob", "Child"})
        self.assertEqual(self.scene.undo_steps[-1], "Origin to Geometry")

    def test_a_refused_origin_adds_no_undo_step(self):
        self.scene.origin_result = False
        before = len(self.scene.undo_steps)
        self.step()
        self.click("org:geometry")
        self.assertEqual(len(self.scene.undo_steps), before)

    def test_to_world_moves_the_selection_as_a_group_and_keeps_the_rotation(self):
        self.step()
        self.click("org:world")
        blob, child = self.scene.get_pose("Blob"), self.scene.get_pose("Child")
        self.assertEqual(blob[0], (0.0, -0.5, -0.5))
        self.assertEqual(child[0], (0.0, 0.5, 0.5))
        self.assertEqual(self.scene.undo_steps[-1], "Object to World Origin")

    def test_to_world_writes_the_parents_before_the_children(self):
        order = []
        original = self.scene.set_pose
        self.scene.set_pose = lambda name, pose: (order.append(name), original(name, pose))[1]
        self.scene.depths = {"Blob": 1, "Child": 0}
        self.step()
        self.click("org:world")
        self.assertEqual(order, ["Child", "Blob"])


class AddAtOriginTests(UiSession):
    def test_the_button_appears_only_with_a_shape_chosen(self):
        self.step()
        self.assertNotIn("org:new", self.items())
        self.click("prim:cone")
        self.assertIn("org:new", self.items())

    def test_it_adds_the_chosen_shape_at_the_world_origin_with_the_hand_size(self):
        self.step()
        self.click("prim:cone")
        self.click("org:new")
        kind, sign, center, axes, size = self.scene.placements[-1]
        self.assertEqual((kind, sign, center), ("cone", "add", (0.0, 0.0, 0.0)))
        self.assertEqual(axes, ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
        self.assertAlmostEqual(size, 2.0 * self.session.sculpt.world_radius())

    def test_it_adds_even_when_subtract_is_chosen_and_never_subtracts(self):
        self.step()
        self.click("prim:cube")
        self.click("primsign:subtract")
        self.click("org:new")
        self.assertEqual(self.scene.placements[-1][:2], ("cube", "add"))

    def test_the_result_note_and_the_undo_log_follow(self):
        self.scene.place_result = (False, "Could not add the shape", 0)
        self.step()
        self.click("prim:cube")
        self.click("org:new")
        self.assertEqual(self.session.tool_state.place_note, "Could not add the shape")


class OriginModeCardTests(UiSession):
    def test_the_origin_tile_shows_its_hint_and_no_axis_row(self):
        self.step()
        self.click("xf:origin")
        items = self.items()
        self.assertTrue(items["xf:origin"].on)
        self.assertEqual(items["xhint"].label, modelpage.XHINTS["origin"])
        self.assertFalse([k for k in items if k.startswith("xfaxis:")])
        self.click("xf:move")
        self.assertIn("xfaxis:free", self.items())


class OriginToolTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 1.0, 1.0), radius=0.3)
        self.scene.add("Other", (1.0, 1.0, 1.0), radius=0.3)
        self.scene.selection = ["Blob", "Other"]
        self.session = Session(self.scene)
        self.session.tool_state.xform = "origin"
        self.t = 0

    def step(self, loc=FRONT, trigger=0.0):
        self.t += 1
        self.session.step(fakes.frame(self.t, right=fakes.hand_at(loc, rot=LEVEL, trigger=trigger)))
        return self.session.view()["xforms"]

    def test_the_markers_are_one_per_selected_origin_and_one_on_the_hand(self):
        found = self.step((0.3, 0.2, 1.1))
        self.assertEqual([item["pivot"] for item in found],
                         [(0.0, 1.0, 1.0), (1.0, 1.0, 1.0), (0.3, 0.2, 1.1)])
        self.assertTrue(all(item["mode"] == "origin" and not item["active"] for item in found))

    def test_there_are_never_more_than_eight_object_markers(self):
        for i in range(12):
            self.scene.add(f"O{i}", (float(i), 2.0, 1.0))
        self.scene.selection = [f"O{i}" for i in range(12)]
        self.assertEqual(len(self.step()), xform_tool.MARKERS + 1)

    def test_the_trigger_puts_every_selected_origin_at_the_hand_in_one_undo_step(self):
        self.step((0.3, 0.2, 1.1))
        self.step((0.3, 0.2, 1.1), 1.0)
        self.step((0.3, 0.2, 1.1), 0.0)
        self.assertEqual(self.scene.origin_calls[-1], [("Blob", (0.3, 0.2, 1.1)), ("Other", (0.3, 0.2, 1.1))])
        self.assertEqual(self.scene.undo_steps.count("VR Origin"), 1)
        self.assertIsNone(self.session.tool_state.xform_note)

    def test_a_refusal_says_why_and_leaves_the_history_alone(self):
        self.scene.origin_result = False
        self.step((0.3, 0.2, 1.1), 1.0)
        self.assertNotIn("VR Origin", self.scene.undo_steps)
        self.assertEqual(self.session.tool_state.xform_note, "Only single-user meshes in Object Mode")

    def test_without_a_selection_it_asks_for_one(self):
        self.scene.selection = []
        self.step((0.3, 0.2, 1.1), 1.0)
        self.assertEqual(self.session.tool_state.xform_note, "Select an object first")
        self.assertEqual(self.scene.origin_calls, [])


class OrderTests(unittest.TestCase):
    def test_the_commands_write_parents_before_children(self):
        scene = fakes.FakeScene()
        scene.add("Parent", (0.0, 0.0, 0.0))
        scene.add("Child", (0.0, 0.0, 1.0))
        scene.depths = {"Child": 1}
        order = []
        original = scene.set_transform
        scene.set_transform = lambda *args: (order.append(args[0]), original(*args))[1]
        rot = (1.0, 0.0, 0.0, 0.0)
        commands.set_transforms(scene, [("Child", (0, 0, 2), rot, (1, 1, 1)),
                                        ("Parent", (0, 0, 1), rot, (1, 1, 1))])
        self.assertEqual(order, ["Parent", "Child"])

    def test_a_drag_and_its_cancel_write_parents_first_too(self):
        scene = fakes.FakeScene()
        scene.add("Parent", (0.0, 1.0, 1.0))
        scene.add("Child", (0.5, 1.0, 1.0))
        scene.depths = {"Child": 1}
        scene.selection = ["Child", "Parent"]
        session = Session(scene)
        session.tool_state.xform = "move"
        order = []
        original = scene.set_transform
        scene.set_transform = lambda *args: (order.append(args[0]), original(*args))[1]
        for t, trigger, loc in ((1, 0.0, FRONT), (2, 1.0, FRONT), (3, 1.0, (0.2, 0.0, 1.0))):
            session.step(fakes.frame(t, right=fakes.hand_at(loc, rot=LEVEL, trigger=trigger)))
        self.assertEqual(order[:2], ["Parent", "Child"])


if __name__ == "__main__":
    unittest.main()
