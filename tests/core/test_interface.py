import unittest

import fakes
from test_menu import HEAD, palm_toward, pointer_at
from vrmodeler.core import frame_layout, mathx, modifiers, pages, panel
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import ToolState
from vrmodeler.core.undolog import Entry


def overlapping(items):
    for a in items:
        for b in items:
            if a is not b and (a.rect[0] < b.rect[2] and b.rect[0] < a.rect[2]
                               and a.rect[1] < b.rect[3] and b.rect[1] < a.rect[3]):
                return (a.key, b.key)
    return None


class UiSession(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.selection = ["Blob"]
        self.session = Session(self.scene)
        fakes.instant_wrist(self)
        self.left = palm_toward(HEAD[0])
        self.head = (HEAD[0], mathx.q_look((0.0, 1.0, 0.0)))
        self.t = 0

    def step(self, right=None):
        self.t += 1
        frame = Frame(t=self.t, head=self.head, left=self.left, right=right or fakes.Hand())
        return self.session.step(frame)

    def items(self):
        return {i.key: i for i in self.session.view()["panel"]["items"]}

    def point(self, key, u=0.5):
        data = self.session.view()["panel"]
        item = self.items()[key]
        local = (item.rect[0] + (item.rect[2] - item.rect[0]) * u, (item.rect[1] + item.rect[3]) / 2.0)
        origin, rot, scale = data["pose"]
        return mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))

    def click(self, key, u=0.5):
        target = self.point(key, u)
        self.step(pointer_at(target, trigger=1.0))
        self.step(pointer_at(target))


class LayoutTests(unittest.TestCase):
    def test_every_mode_and_page_fits_without_overlaps(self):
        mods = [{"name": "Mirror", "type": "MIRROR", "show": True,
                 "values": {"use_axis:0": True, "use_axis:1": False, "use_axis:2": False}},
                {"name": "Bevel", "type": "BEVEL", "show": False,
                 "values": {"width": 0.01, "segments": 2}}]
        tools = ToolState()
        for mode in ("OBJECT", "SCULPT", "EDIT"):
            tools.sync(mode)
            for page in frame_layout.pages.PAGES:
                state = {"mode": mode, "can_edit": True, "tool": tools.tool, "page": page,
                         "tabs": ("A",), "modifiers": mods, "open_mod": "Bevel",
                         "catalog": [("Add", ["Draw"])], "strength": 0.5, "direction": "ADD",
                         "mirror": (False, False, False), "select_mode": (False, True, False)}
                built = frame_layout.layout(state)
                self.assertIsNone(overlapping(built.items), (mode, page))
                for item in built.items:
                    self.assertTrue(-panel.WIDTH / 2.0 <= item.rect[0] < item.rect[2]
                                    <= panel.WIDTH / 2.0, item.key)
                    self.assertTrue(-built.height <= item.rect[1] < item.rect[3] <= 0.0, item.key)

    def test_edit_header_has_select_modes_and_toolbar(self):
        built = frame_layout.layout({"mode": "EDIT", "can_edit": True, "tool": "move",
                                     "select_mode": (False, True, False), "page": "Mesh",
                                     "tabs": ("Mesh", "Modifiers")})
        items = {i.key: i for i in built.items}
        self.assertEqual([items[f"smode:{i}"].on for i in range(3)], [False, True, False])
        self.assertEqual(items["smode:1"].icon, ("glyph", "edge"))
        self.assertTrue(items["tool:move"].on)
        self.assertEqual(items["tool:extrude"].icon, ("tool", "extrude"))
        self.assertIn("op:subdivide", items)
        self.assertTrue(items["ptab:Mesh"].on)

    def test_status_and_modifier_units(self):
        self.assertEqual(pages.status({"mode": "EDIT", "object": "Cube", "counts": (2, 8)}),
                         "Edit Mode  |  Cube  |  Verts 2/8")
        width = modifiers.params("BEVEL")[0]
        for value in (0.0005, 0.01, 0.2):
            self.assertAlmostEqual(modifiers.from_unit(width, modifiers.to_unit(width, value)), value)
        levels = modifiers.params("SUBSURF")[0]
        self.assertEqual(modifiers.from_unit(levels, 0.49), 3)
        self.assertEqual(modifiers.text(levels, 2), "Levels 2")
        self.assertEqual(modifiers.text(width, 0.01), "Width 1.00 cm")


class ModeAndModifierTests(UiSession):
    def test_header_switches_to_edit_mode_with_edit_tools(self):
        self.step()
        self.click("mode:EDIT")
        self.assertEqual(self.scene.edit_object, "Blob")
        self.assertEqual(self.session.undo_log.last(), Entry("mode", 1))
        self.step()
        items = self.items()
        self.assertTrue(items["tool:select"].on)
        self.assertIn("smode:2", items)
        self.click("smode:2")
        self.assertEqual(self.scene.select_mode, [False, False, True])
        self.click("op:subdivide")
        self.assertEqual(self.scene.edit_calls[-1], ("op", "subdivide"))
        self.assertEqual(self.session.undo_log.last(), Entry("edit", 1))
        self.click("mode:SCULPT")
        self.assertEqual(self.session.tool_state.tool, "brush")
        self.click("mode:EDIT")
        self.assertEqual(self.session.tool_state.tool, "select")

    def test_add_primitive_in_front_of_the_head(self):
        self.step()
        self.click("add:cube")
        kind, location, size = self.scene.added[0]
        self.assertEqual(kind, "cube")
        self.assertGreater(location[1], HEAD[0][1] + 0.3)
        self.assertAlmostEqual(location[2], HEAD[0][2])
        self.assertEqual(self.scene.undo_steps, ["Add Cube"])
        self.assertEqual(self.session.undo_log.last(), Entry("object", 1))

    def test_modifier_stack_add_toggle_slide_and_undo_values(self):
        self.step()
        self.click("ptab:Modifiers")
        self.click("madd")
        self.click("madd:MIRROR")
        self.click("madd")
        self.click("madd:SUBSURF")
        self.assertEqual([m["name"] for m in self.scene.mods], ["Mirror", "Subsurf"])
        self.assertEqual(self.scene.undo_steps, ["Add Modifier", "Add Modifier"])
        self.click("mopen:0")
        self.click("mset:0:use_axis:1")
        self.assertTrue(self.scene.mods[0]["values"]["use_axis:1"])
        log = self.session.undo_log
        self.assertEqual(log.plan("undo"), ("values", (("Mirror", "use_axis:1", False),)))
        self.click("mopen:1")
        target = self.point("mset:1:levels", 0.99)
        self.step(pointer_at(target, trigger=1.0))
        self.assertEqual(self.scene.mods[1]["values"]["levels"], 6)
        self.step(pointer_at(target))
        self.assertEqual(log.last(), Entry("values", 0, (("Subsurf", "levels", 1),),
                                           (("Subsurf", "levels", 6),)))
        self.click("mshow:1")
        self.assertFalse(self.scene.mods[1]["show"])
        self.click("mup:1")
        self.assertEqual([m["name"] for m in self.scene.mods], ["Subsurf", "Mirror"])
        self.click("mapply:0")
        self.click("mdel:0")
        self.assertEqual(self.scene.mods, [])
        self.assertIn(("apply", "Subsurf"), self.scene.edit_calls)


if __name__ == "__main__":
    unittest.main()
