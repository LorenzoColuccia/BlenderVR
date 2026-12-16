import unittest

import fakes
from test_menu import HEAD, WRIST, palm_away, palm_toward, pointer_at
from vrmodeler.core import blade, frame_layout, mathx, overlay, pages, panel, placement
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry


class PanelLayoutTests(unittest.TestCase):
    def test_object_mode_layout(self):
        built = frame_layout.layout({"mode": "OBJECT", "can_edit": False, "fps": 72.0,
                                     "tabs": ("Object",), "page": "Object"})
        items = {i.key: i for i in built.items}
        self.assertFalse(items["mode:SCULPT"].enabled)
        self.assertTrue(items["mode:OBJECT"].on)
        self.assertEqual(items["fps"].label, "72 fps")
        self.assertTrue(all(-built.height <= i.rect[1] < i.rect[3] <= 0.0 for i in built.items))
        self.assertEqual([k for k, _ in built.regions].count("card"), 5)

    def test_sculpt_layout_fits_and_rows_do_not_overlap(self):
        state = {"mode": "SCULPT", "brush": "Clay", "radius": 0.05, "strength": None,
                 "direction": None, "mirror": None, "can_edit": True, "tool": "brush",
                 "tabs": ("Brushes", "Mask"), "page": "Brushes"}
        built = frame_layout.layout(state)
        items, height = built.items, built.height
        self.assertEqual(sum(1 for i in items if i.key.startswith("brush:")), len(pages.FAVORITES))
        self.assertEqual([i.key for i in items if i.key.startswith("tool:")],
                         ["tool:brush", "tool:shape", "tool:line_project", "tool:line_trim",
                          "tool:line_mask", "tool:knife", "tool:deform", "tool:metro"])
        for item in items:
            self.assertTrue(-panel.WIDTH / 2.0 <= item.rect[0] < item.rect[2] <= panel.WIDTH / 2.0)
            self.assertTrue(-height <= item.rect[1])
        for a in items:
            for b in items:
                if a is not b:
                    self.assertFalse(a.rect[0] < b.rect[2] and b.rect[0] < a.rect[2]
                                     and a.rect[1] < b.rect[3] and b.rect[1] < a.rect[3])
        self.assertFalse(next(i for i in items if i.key == "strength").enabled)
        self.assertIsNone(panel.hit(items, (0.0, -0.0345)))

    def test_radius_scale_roundtrip(self):
        for radius in (0.005, 0.03, 0.3):
            self.assertAlmostEqual(panel.unit_radius(panel.radius_unit(radius)), radius)
        self.assertEqual(panel.radius_unit(10.0), 1.0)


class PanelToolsTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 1.0
        self.session = Session(self.scene)
        fakes.open_menu(self)
        self.left = palm_toward(HEAD[0])

    def step(self, t, right=None):
        frame = Frame(t=t, head=HEAD, left=self.left, right=right or fakes.Hand())
        return self.session.step(frame)

    def click(self, t, key):
        data = self.session.view()["panel"]
        item = next(i for i in data["items"] if i.key == key)
        local = ((item.rect[0] + item.rect[2]) / 2.0, (item.rect[1] + item.rect[3]) / 2.0)
        origin, rot, scale = data["pose"]
        target = mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))
        self.step(t, pointer_at(target, trigger=1.0))
        self.step(t + 1, pointer_at(target))

    def keys(self):
        return [i.key for i in self.session.view()["panel"]["items"]]

    def test_panel_is_rigidly_anchored_to_the_controller(self):
        self.step(0)
        first = self.session.view()["panel"]
        origin, rot, scale = first["pose"]
        normal = mathx.q_rotate(rot, (0.0, 0.0, 1.0))
        up = mathx.q_rotate(rot, (0.0, 1.0, 0.0))
        centre = mathx.sub(origin, mathx.mul(up, placement.REFERENCE_HEIGHT / 2.0))
        self.assertGreater(mathx.dot(normal, mathx.normalize(mathx.sub(HEAD[0], WRIST))), 0.999)
        self.assertAlmostEqual(mathx.dot(mathx.sub(centre, WRIST), normal), -0.10)
        self.assertGreaterEqual(mathx.distance(centre, HEAD[0]), 0.5)
        before = mathx.pose_mul(mathx.pose_inv(self.left.grip), (origin, rot))
        self.left = fakes.hand_at(mathx.add(WRIST, (0.1, 0.1, -0.05)),
                                  rot=mathx.q_mul(mathx.q_from_axis_angle((0.0, 0.0, 1.0), 0.6),
                                                  self.left.grip[1]))
        self.step(1)
        moved = self.session.view()["panel"]["pose"]
        after = mathx.pose_mul(mathx.pose_inv(self.left.grip), (moved[0], moved[1]))
        self.assertLess(mathx.distance(before[0], after[0]), 1e-9)
        self.assertLess(mathx.q_angle(before[1], after[1]), 1e-6)

    def test_expand_shows_catalog_tabs_and_brush_icons(self):
        self.step(0)
        self.assertIn("brush:Mask", self.keys())
        self.click(1, "brushes:all")
        keys = self.keys()
        self.assertIn("cat:Transform", keys)
        self.assertIn("brush:Clay", keys)
        self.assertNotIn("brush:Mask", keys)
        self.click(3, "cat:Transform")
        self.assertIn("brush:Snake Hook", self.keys())
        tile = next(i for i in self.session.view()["panel"]["items"] if i.key == "brush:Grab")
        self.assertEqual(tile.icon, ("brush", "Grab"))
        self.click(5, "brush:Grab")
        self.assertEqual(self.scene.brush["name"], "Grab")

    def test_knife_tile_turns_trigger_into_a_knife_and_shows_how_to_use_it(self):
        self.step(0)
        self.click(1, "tool:knife")
        self.assertEqual(self.session.tool_state.tool, "knife")
        keys = self.keys()
        self.assertIn("hint", keys)
        self.assertIn("hint2", keys)
        self.assertEqual(self.session.view()["blades"], [])
        labels = {i.key: i.label for i in self.session.view()["panel"]["items"]}
        self.assertIn("draw a curve", labels["hint"])
        self.assertEqual(labels["tool:knife"], "Knife")

    def test_line_tool_turns_trigger_into_a_blade(self):
        self.step(0)
        self.click(1, "tool:line_project")
        self.session.menu.pinned = False
        self.left = palm_away()
        aim = fakes.hand_at((0.0, 1.0, 1.0), rot=mathx.q_look((0.0, 1.0, 0.0)))
        self.step(3, aim)
        view = self.session.view()
        self.assertEqual(view["brushes"], [])
        self.assertEqual([(b["side"], b["state"]) for b in view["blades"]], [("right", "ready")])
        self.assertEqual(view["sculpt_target"], "Blob")
        right = view["blades"][0]
        self.assertEqual(right["side"], "right")
        self.assertLess(mathx.distance(right["normal"], (1.0, 0.0, 0.0)), 1e-9)
        self.assertAlmostEqual(blade.plane(right)[3], mathx.dot(right["normal"], right["origin"]))
        colors = [color for color, _, _ in overlay.segments(view)]
        self.assertNotIn(overlay.COLORS["blade_ready"], colors)
        aim.trigger = 1.0
        self.step(4, aim)
        self.assertEqual(self.scene.dabs, [])
        self.assertEqual(self.session.view()["blades"][0]["state"], "armed")
        aim.trigger = 0.0
        self.step(5, aim)
        tool, origin, forward, up = self.scene.lines[0]
        self.assertEqual((tool, origin), ("line_project", (0.0, 1.0, 1.0)))
        self.assertLess(mathx.distance(forward, (0.0, 1.0, 0.0)), 1e-9)
        self.assertLess(abs(mathx.dot(forward, up)), 1e-9)
        self.assertEqual(self.session.undo_log.last(), Entry("line", 1))
        self.scene.line_ok = False
        aim.trigger = 1.0
        self.step(6, aim)
        aim.trigger = 0.0
        self.step(7, aim)
        self.assertEqual((self.session.blade.cuts, self.session.blade.failed), (1, 1))
        self.left = palm_toward(HEAD[0])
        self.session.menu.pinned = True
        self.step(8)
        self.click(9, "brush:Clay")
        self.assertEqual(self.session.tool_state.tool, "brush")


if __name__ == "__main__":
    unittest.main()
