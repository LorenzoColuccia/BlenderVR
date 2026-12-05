import unittest

import bl
from bl import bpy
from vrmodeler.blender.brush_settings import opposite
from vrmodeler.blender.scene import BlenderScene


class BrushSettingsTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()

    def tearDown(self):
        if self.cube.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    def test_object_mode_state(self):
        self.assertEqual(self.scene.panel_state(),
                         {"mode": "OBJECT", "can_edit": True, "object": "Box"})
        self.assertFalse(self.scene.set_mode("OBJECT"))

    def test_sculpt_settings_round_trip(self):
        self.assertEqual(self.scene.set_mode("SCULPT"), 0)
        self.assertEqual(self.scene.current_mode(), "SCULPT")
        state = self.scene.panel_state()
        self.assertEqual(state["mode"], "SCULPT")
        self.assertEqual(state["mirror"], (False, False, False))
        self.assertEqual(state["direction"], "ADD")
        self.scene.set_mirror(0, True)
        self.assertTrue(self.cube.data.use_mirror_x)
        self.assertTrue(self.scene.flip_direction())
        self.scene.set_strength(1.5)
        state = self.scene.panel_state()
        self.assertEqual(state["direction"], "SUBTRACT")
        self.assertEqual(state["strength"], 1.0)
        self.assertTrue(self.scene.set_brush("Clay Strips"))
        self.assertEqual(self.scene.panel_state()["brush"], "Clay Strips")
        self.assertEqual(self.scene.sculpt_brush(), "CLAY_STRIPS")
        self.assertFalse(self.scene.set_brush("No Such Brush"))
        self.scene.set_mode("OBJECT")
        self.assertEqual(self.scene.current_mode(), "OBJECT")
        self.assertEqual(self.cube.mode, "OBJECT")

    def test_opposite_directions(self):
        self.assertEqual(opposite("PINCH"), "MAGNIFY")
        self.assertEqual(opposite("INFLATE"), "DEFLATE")
        self.assertIsNone(opposite("DEFAULT"))




class IconAndLineTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        bpy.context.view_layer.objects.active = bpy.data.objects["Box"]

    def test_catalog_tabs_previews_and_tool_icons(self):
        from vrmodeler.blender import icons
        scene = BlenderScene()
        catalog = scene.brush_catalog()
        tabs = [tab for tab, _ in catalog]
        self.assertEqual(tabs[:3], ["Add & Subtract", "Contrast", "Transform"])
        self.assertNotIn("Simulation", tabs)
        names = dict(catalog)
        self.assertIn("Clay Strips", names["Add & Subtract"])
        size = icons.CACHE["size"]
        self.assertEqual(icons.CACHE["pixels"]["Clay Strips"].shape, (size, size, 4))
        self.assertEqual(len(bpy.data.brushes), 0)
        points, colors = icons.tool_triangles("line_project")
        self.assertEqual(len(points), len(colors))
        self.assertEqual(len(points) % 3, 0)

    def test_shipped_icons_match_this_blender(self):
        from vrmodeler.blender import icons
        from vrmodeler.blender.brush_settings import ESSENTIALS
        import os
        path = os.path.join(bpy.utils.system_resource("DATAFILES", path="assets"),
                            ESSENTIALS.split("/Brush/")[0])
        with bpy.data.libraries.load(path) as (source, _):
            available = set(source.brushes)
        for _, names in icons.load():
            self.assertTrue(set(names) <= available)

    def test_line_gesture_needs_a_window_and_scale_aware_radius(self):
        from vrmodeler.blender.sculpt_bridge import object_scale
        scene = BlenderScene()
        self.assertFalse(scene.line_gesture("line_project", (0, 0, 0), (0, 1, 0), (0, 0, 1)))
        cube = bpy.data.objects["Box"]
        cube.scale = (0.5, 0.5, 0.5)
        bpy.context.view_layer.update()
        self.assertAlmostEqual(object_scale(cube), 0.5, places=5)


class SurfaceArrayTests(unittest.TestCase):
    def test_mesh_arrays_with_and_without_mask(self):
        from vrmodeler.blender import surface
        bl.reset_scene()
        cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = cube
        positions, mask, triangles = surface.mesh_arrays(cube)
        self.assertEqual(positions.shape, (len(cube.data.vertices), 3))
        self.assertEqual(triangles.shape, (12, 3))
        self.assertFalse(mask.any())
        attribute = cube.data.attributes.new(surface.MASK_NAME, "FLOAT", "POINT")
        attribute.data[0].value = 0.5
        self.assertEqual(float(surface.read_mask(cube)[0]), 0.5)
        version = surface.STATE["version"]
        surface.mark_changed()
        self.assertEqual(surface.STATE["version"], version + 1)
        cut = surface.pick_cut({"blades": [{"side": "left", "state": "ready"},
                                           {"side": "right", "state": "ready"}]})
        self.assertEqual(cut["side"], "right")
        self.assertIsNone(surface.pick_cut({}))


if __name__ == "__main__":
    unittest.main()
