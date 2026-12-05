import unittest

import bl
import bpy

from vrmodeler.blender import scene_look
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.core import frame_layout, look
from vrmodeler.core.session import Session


def viewports():
    return [(space.type, space.shading.type, space.shading.light, space.shading.show_cavity)
            for screen in bpy.data.screens for area in screen.areas for space in area.spaces
            if space.type == "VIEW_3D"]


class LookInBlenderTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.scene = BlenderScene()
        self.shading = bpy.context.window_manager.xr_session_settings.shading

    def tearDown(self):
        self.scene.close()

    def test_it_reads_the_look_the_headset_view_has_now(self):
        state = self.scene.look_state()
        self.assertEqual((state["type"], state["light"]), ("SOLID", "STUDIO"))
        self.assertEqual(state["color"], self.shading.color_type)
        self.assertGreater(state["count"], 1)
        self.assertEqual(state["name"], self.shading.studio_light)
        self.assertGreaterEqual(state["index"], 0)
        self.assertTrue(state["floor"])
        self.assertFalse(state["cavity"] or state["outline"] or state["xray"])

    def test_matcap_starts_on_clay_and_the_arrows_walk_the_whole_list(self):
        self.assertTrue(self.scene.look_set("light", "MATCAP"))
        state = self.scene.look_state()
        self.assertEqual((state["light"], state["name"], state["index"]), ("MATCAP", "clay_brown.exr", 0))
        self.assertEqual(self.shading.studio_light, "clay_brown.exr")
        listing = scene_look.names("MATCAP")
        self.assertEqual(state["count"], len(listing))
        self.assertTrue(self.scene.look_step(1))
        self.assertEqual(self.scene.look_state()["name"], listing[1])
        self.assertTrue(self.scene.look_step(-1))
        self.assertTrue(self.scene.look_step(-1))
        self.assertEqual(self.scene.look_state()["name"], listing[-1])
        self.assertTrue(self.scene.look_step(1))
        self.assertEqual(self.scene.look_state()["name"], listing[0])
        seen = []
        for _ in listing:
            seen.append(self.scene.look_state()["name"])
            self.scene.look_step(1)
        self.assertEqual(sorted(seen), sorted(listing))

    def test_going_back_to_matcap_keeps_the_one_that_was_chosen(self):
        self.scene.look_set("light", "MATCAP")
        self.scene.look_step(1)
        chosen = self.scene.look_state()["name"]
        self.scene.look_set("light", "STUDIO")
        self.scene.look_set("light", "MATCAP")
        self.assertEqual(self.scene.look_state()["name"], chosen)
        self.scene.look_set("light", "MATCAP")
        self.assertEqual(self.scene.look_state()["name"], chosen)

    def test_a_matcap_the_view_already_had_is_kept_when_coming_back_to_matcap(self):
        self.shading.light = "MATCAP"
        self.shading.studio_light = "resin.exr"
        self.assertEqual(self.scene.look_state()["name"], "resin.exr")
        self.scene.look_set("light", "STUDIO")
        self.scene.look_set("light", "MATCAP")
        self.assertEqual(self.scene.look_state()["name"], "resin.exr")

    def test_without_headset_settings_the_page_gets_none_instead_of_an_error(self):
        def broken():
            raise AttributeError("no xr")

        saved = scene_look.settings
        scene_look.settings = broken
        try:
            self.assertIsNone(self.scene.look_state())
            built = frame_layout.layout({"mode": "OBJECT", "page": "Look", "tabs": ("Object",),
                                         "look": self.scene.look_state()})
        finally:
            scene_look.settings = saved
        self.assertIn("hint", [item.key for item in built.items])

    def test_the_toggles_write_the_headset_settings_and_read_them_back(self):
        xr = bpy.context.window_manager.xr_session_settings
        for key, attr in (("cavity", "show_cavity"), ("outline", "show_object_outline"),
                          ("xray", "show_xray"), ("world", "use_world_space_lighting")):
            self.assertTrue(self.scene.look_set(key, True))
            self.assertTrue(getattr(self.shading, attr), key)
            self.assertTrue(self.scene.look_state()[key], key)
            self.assertTrue(self.scene.look_set(key, False))
            self.assertFalse(getattr(self.shading, attr), key)
        self.assertTrue(self.scene.look_set("floor", False))
        self.assertFalse(xr.show_floor)
        self.assertFalse(self.scene.look_state()["floor"])
        self.assertTrue(self.scene.look_set("color", "SINGLE"))
        self.assertEqual(self.shading.color_type, "SINGLE")

    def test_xray_means_the_wireframe_one_while_the_view_is_wireframe(self):
        self.scene.look_set("type", "WIREFRAME")
        self.shading.show_xray_wireframe = False
        self.assertFalse(self.scene.look_state()["xray"])
        self.scene.look_set("xray", True)
        self.assertTrue(self.shading.show_xray_wireframe)
        self.assertFalse(self.shading.show_xray)
        self.assertTrue(self.scene.look_state()["xray"])

    def test_the_material_view_walks_the_environments(self):
        self.assertTrue(self.scene.look_set("type", "MATERIAL"))
        state = self.scene.look_state()
        self.assertGreater(state["count"], 1)
        first = state["name"]
        self.assertTrue(self.scene.look_step(1))
        self.assertNotEqual(self.scene.look_state()["name"], first)

    def test_where_there_is_no_list_the_arrows_do_nothing(self):
        self.scene.look_set("light", "FLAT")
        state = self.scene.look_state()
        self.assertEqual((state["name"], state["count"], state["index"]), (None, 0, -1))
        self.assertFalse(self.scene.look_step(1))
        self.scene.look_set("type", "WIREFRAME")
        self.assertFalse(self.scene.look_step(-1))

    def test_a_value_blender_does_not_have_is_refused_and_changes_nothing(self):
        before = self.scene.look_state()
        for key, value in (("type", "RENDERED"), ("type", "NOPE"), ("light", "NOPE"),
                           ("color", "RANDOM"), ("nothing", True)):
            self.assertFalse(self.scene.look_set(key, value), (key, value))
        self.assertEqual(self.scene.look_state(), before)

    def test_reset_goes_back_to_how_the_view_was_when_the_page_was_first_read(self):
        self.shading.show_cavity = True
        before = self.scene.look_state()
        self.scene.look_set("light", "MATCAP")
        self.scene.look_step(2)
        self.scene.look_set("type", "WIREFRAME")
        self.scene.look_set("cavity", False)
        self.scene.look_set("outline", True)
        self.scene.look_set("floor", False)
        self.scene.look_set("color", "VERTEX")
        self.scene.look_reset()
        self.assertEqual(self.scene.look_state(), before)
        self.assertEqual(self.shading.color_type, before["color"])

    def test_a_new_scene_forgets_the_old_start(self):
        self.scene.look_state()
        self.scene.look_set("cavity", True)
        self.scene.close()
        self.scene = BlenderScene()
        self.assertTrue(self.scene.look_state()["cavity"])
        self.scene.look_set("cavity", False)
        self.scene.look_reset()
        self.assertTrue(self.scene.look_state()["cavity"])

    def test_the_desktop_viewports_are_left_alone(self):
        before = viewports()
        self.scene.look_state()
        self.scene.look_set("light", "MATCAP")
        self.scene.look_set("cavity", True)
        self.scene.look_set("type", "WIREFRAME")
        self.scene.look_reset()
        self.assertEqual(viewports(), before)

    def test_the_panel_page_is_built_from_the_real_settings(self):
        session = Session(self.scene)
        session.tool_state.open_page("Look")
        state = session.menu.state()
        self.assertEqual(state["page"], "Look")
        self.assertEqual(state["look"], self.scene.look_state())
        built = frame_layout.layout(state)
        keys = [item.key for item in built.items]
        for key in ("look:type:SOLID", "look:light:STUDIO", "look:step:1", "look:fx:cavity"):
            self.assertIn(key, keys)
        label = next(item.label for item in built.items if item.key == "look-name")
        self.assertEqual(label, look.name_text(state["look"]))


if __name__ == "__main__":
    unittest.main()
