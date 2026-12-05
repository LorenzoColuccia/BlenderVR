import unittest

import bl
import numpy as np
from bl import bpy
from vrmodeler.blender import edit_overlay, edit_shapes, object_ops, theme, widgets
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core.panel import Item

DOWN = (0.0, 0.0, -1.0)


class ModifierAndObjectTests(unittest.TestCase):
    def setUp(self):
        self.cube = bl.reset_scene()
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def test_modifier_stack_round_trip(self):
        self.assertEqual(self.scene.modifier_add("MIRROR"), "Mirror")
        self.assertEqual(self.scene.modifier_add("BEVEL"), "Bevel")
        self.assertIsNone(self.scene.modifier_add("NOT_A_MODIFIER"))
        state = self.scene.modifier_state()
        self.assertEqual([m["type"] for m in state], ["MIRROR", "BEVEL"])
        self.assertEqual(state[0]["values"]["use_axis:0"], True)
        self.assertAlmostEqual(state[1]["values"]["width"], 0.02, places=6)
        self.scene.modifier_set("Mirror", "use_axis:2", True)
        self.assertEqual(tuple(self.cube.modifiers["Mirror"].use_axis), (True, False, True))
        self.scene.modifier_set("Bevel", "segments", 3.7)
        self.assertEqual(self.scene.modifier_get("Bevel", "segments"), 3)
        self.scene.modifier_set("Bevel", "show_viewport", False)
        self.assertFalse(self.scene.modifier_state()[1]["show"])
        self.assertTrue(self.scene.modifier_move("Bevel", -1))
        self.assertFalse(self.scene.modifier_move("Bevel", -1))
        self.assertEqual([m.name for m in self.cube.modifiers], ["Bevel", "Mirror"])
        self.assertTrue(self.scene.modifier_remove("Mirror"))
        self.assertFalse(self.scene.undo_push("Remove Modifier"))

    def test_apply_subdivision_changes_the_mesh(self):
        self.scene.modifier_add("SUBSURF")
        self.assertTrue(self.scene.modifier_apply("Subdivision"))
        self.assertEqual(len(self.cube.modifiers), 0)
        self.assertEqual(len(self.cube.data.vertices), 26)

    def test_add_primitive_with_real_size(self):
        self.assertTrue(self.scene.add_primitive("cylinder", (1.0, 2.0, 3.0), 0.2))
        obj = bpy.context.view_layer.objects.active
        self.assertEqual(tuple(round(v, 4) for v in obj.location), (1.0, 2.0, 3.0))
        self.assertAlmostEqual(obj.dimensions[2], 0.2, places=4)
        self.assertEqual(tuple(obj.scale), (1.0, 1.0, 1.0))
        self.assertTrue(self.scene.object_op("shade_smooth"))
        self.assertFalse(object_ops.add_primitive("teapot", (0, 0, 0), 1.0))


class EditModeTests(unittest.TestCase):
    def setUp(self):
        self.cube = bl.reset_scene()
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()
        self.scene.set_mode("EDIT")

    def tearDown(self):
        if self.cube.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    def mesh_counts(self):
        self.cube.update_from_editmode()
        return len(self.cube.data.vertices), len(self.cube.data.polygons)

    def top_z(self):
        self.cube.update_from_editmode()
        return max(v.co.z for v in self.cube.data.vertices)

    def test_pick_by_select_mode_and_select(self):
        self.assertEqual(self.scene.edit_target(), "Box")
        self.assertEqual(self.scene.current_mode(), "EDIT")
        self.scene.set_select_mode(2)
        face = self.scene.edit_pick((0.0, 3.0, 5.0), DOWN)
        self.assertEqual(face["kind"], "FACE")
        self.assertEqual(len(face["points"]), 4)
        self.assertAlmostEqual(face["point"][2], 0.5, places=5)
        self.scene.set_select_mode(0)
        vert = self.scene.edit_pick((0.45, 3.45, 5.0), DOWN)
        self.assertEqual(vert["kind"], "VERT")
        self.assertEqual(tuple(round(v, 4) for v in vert["points"][0]), (0.5, 3.5, 0.5))
        self.assertIsNone(self.scene.edit_pick((9.0, 9.0, 5.0), DOWN))
        self.assertFalse(self.scene.edit_select(vert, False))
        self.assertEqual(self.scene.panel_state()["counts"][0], 1)

    def test_move_extrude_and_cancel(self):
        self.scene.set_select_mode(2)
        face = self.scene.edit_pick((0.0, 3.0, 5.0), DOWN)
        self.scene.edit_select(face, False)
        self.assertTrue(self.scene.edit_begin("move", face, {"segments": 1}))
        self.assertIsNone(self.scene.edit_pick((0.0, 3.0, 5.0), DOWN))
        self.scene.edit_update((0.0, 0.0, 0.25))
        self.assertAlmostEqual(self.top_z(), 0.75, places=5)
        self.scene.edit_end(True, "Move")
        self.assertAlmostEqual(self.top_z(), 0.75, places=5)
        face = self.scene.edit_pick((0.0, 3.0, 5.0), DOWN)
        self.scene.edit_begin("extrude", face, {"segments": 1})
        self.scene.edit_update((0.0, 0.0, 0.25))
        self.assertEqual(self.mesh_counts(), (12, 10))
        self.assertAlmostEqual(self.top_z(), 1.0, places=5)
        self.scene.edit_end(False, "Extrude Region")
        self.assertEqual(self.mesh_counts(), (8, 6))
        self.assertAlmostEqual(self.top_z(), 0.75, places=5)

    def test_inset_and_bevel_follow_the_amount(self):
        self.scene.set_select_mode(2)
        face = self.scene.edit_pick((0.0, 3.0, 5.0), DOWN)
        self.scene.edit_select(face, False)
        self.scene.edit_begin("inset", face, {"segments": 1})
        self.scene.edit_update(0.1)
        self.scene.edit_update(0.2)
        self.assertEqual(self.mesh_counts(), (12, 10))
        self.scene.edit_end(True, "Inset Faces")
        self.scene.set_select_mode(1)
        edge = self.scene.edit_pick((0.0, 2.55, 5.0), DOWN)
        self.assertEqual(edge["kind"], "EDGE")
        self.scene.edit_select(edge, False)
        self.scene.edit_begin("bevel", edge, {"segments": 2})
        self.scene.edit_update(0.05)
        self.assertGreater(self.mesh_counts()[1], 10)
        self.scene.edit_end(False, "Bevel")
        self.assertEqual(self.mesh_counts(), (12, 10))
        self.assertTrue(self.scene.edit_op("subdivide") is False)
        self.assertGreater(self.mesh_counts()[0], 12)

    def test_overlay_arrays_and_shapes(self):
        arrays = edit_overlay.mesh_arrays(self.cube)
        self.assertEqual(arrays[0].shape, (8, 3))
        self.assertEqual(arrays[3].shape, (12, 2))
        parts = edit_shapes.mesh_parts(*arrays, theme.edit_colors())
        attrs, index = parts["edges"]
        self.assertEqual(attrs["pos"].shape, (48, 3))
        self.assertEqual(index.shape, (24, 3))
        self.assertEqual(parts["faces"][0]["pos"].shape, (36, 3))
        hover = edit_shapes.hover_parts({"kind": "FACE", "points": [(0, 0, 0), (1, 0, 0),
                                                                    (1, 1, 0), (0, 1, 0)]},
                                        (1.0, 1.0, 1.0, 1.0))
        self.assertEqual(hover["faces"][1].shape, (2, 3))
        edit_overlay.prepare("Box")
        self.assertEqual(set(edit_overlay.STATE["arrays"]["parts"]), {"faces", "edges", "verts"})
        edit_overlay.prepare(None)
        self.assertIsNone(edit_overlay.STATE["arrays"])


class ThemeTests(unittest.TestCase):
    def test_theme_and_widgets(self):
        theme.reset()
        palette = theme.colors()
        self.assertEqual(len(palette["widgets"]["wcol_regular"]["inner"]), 4)
        self.assertEqual(palette["regions"]["header"][3], 1.0)
        on = Item("tool:move", "Move", (0.0, 0.0, 0.03, 0.03), "tool", on=True)
        shapes, color = widgets.widget(on, None, palette)
        self.assertEqual(shapes[1][1], palette["widgets"]["wcol_toolbar_item"]["inner_sel"])
        eye = Item("mshow:0", "eye", (0.0, 0.0, 0.02, 0.02), "glyph", on=False)
        shapes, color = widgets.widget(eye, None, palette)
        self.assertEqual(shapes, [])
        self.assertLess(color[3], 1.0)
        self.assertEqual(len(widgets.rounded((0, 0, 1, 1), 0.2)) % 3, 0)
        self.assertTrue(np.allclose(edit_shapes.colors(np.array([True, False]), (1, 0, 0, 1),
                                                       (0, 0, 0, 1))[0], (1, 0, 0, 1)))

    def test_each_work_mode_has_its_own_color_lit_when_it_is_the_current_one(self):
        palette = theme.colors()
        rect = (0.0, 0.0, 0.05, 0.024)
        fills = {}
        for key in widgets.MODE_COLORS:
            for lit in (True, False):
                shapes, _ = widgets.widget(Item(key, "Mode", rect, "mode", on=lit), None, palette)
                fills[key, lit] = shapes[1][1]
        self.assertEqual(len({fills[key, True] for key in widgets.MODE_COLORS}), 3)
        self.assertEqual(len({fills[key, False] for key in widgets.MODE_COLORS}), 3)
        for key in widgets.MODE_COLORS:
            self.assertTrue(all(a > b for a, b in zip(fills[key, True][:3], fills[key, False][:3])))
            self.assertNotEqual(fills[key, False], palette["widgets"]["wcol_radio"]["inner"])
        shapes, _ = widgets.widget(Item("mode:EDIT", "Edit", rect, "mode", on=False), "mode:EDIT",
                                   palette)
        self.assertGreater(shapes[1][1][0], fills["mode:EDIT", False][0])
        other = Item("mode:SCULPT", "Sculpt", rect, "mode", on=True, enabled=False)
        self.assertLess(widgets.widget(other, None, palette)[0][1][1][3], 1.0)


if __name__ == "__main__":
    unittest.main()
