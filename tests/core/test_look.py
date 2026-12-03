import unittest

from test_interface import overlapping

from vrmodeler.core import frame_layout, glyphs, look, panel
from vrmodeler.core.toolstate import UTILITIES


class LookRules(unittest.TestCase):
    def test_titles_are_readable_names(self):
        self.assertEqual(look.title("clay_brown.exr"), "Clay Brown")
        self.assertEqual(look.title("studio.sl"), "Studio")
        self.assertEqual(look.title("check_normal+y.exr"), "Check Normal+Y")
        self.assertEqual(look.title(None), "-")
        self.assertEqual(look.title(""), "-")

    def test_clay_comes_first_and_the_test_patterns_last(self):
        names = ["basic_dark.exr", "check_gradient.exr", "clay_warm.exr", "brush_thumbnail_preview.exr",
                 "clay_brown.exr", "resin.exr"]
        self.assertEqual(look.ordered(names), ["clay_brown.exr", "clay_warm.exr", "basic_dark.exr",
                                               "resin.exr", "brush_thumbnail_preview.exr",
                                               "check_gradient.exr"])
        self.assertEqual(look.ordered([]), [])

    def test_the_position_is_shown_only_when_there_is_a_list_to_walk(self):
        self.assertEqual(look.name_text({"name": "clay_brown.exr", "index": 0, "count": 27}),
                         "Clay Brown  1/27")
        self.assertEqual(look.name_text({"name": "clay_brown.exr", "index": -1, "count": 27}),
                         "Clay Brown")
        self.assertEqual(look.name_text({"name": "studio.sl", "index": 0, "count": 1}), "Studio")
        self.assertEqual(look.name_text({"name": None, "index": -1, "count": 0}), "-")
        self.assertEqual(look.name_text({}), "-")

    def test_only_solid_shading_has_the_light_color_cavity_and_outline(self):
        solid = look.enabled({"type": "SOLID", "light": "STUDIO", "count": 5})
        self.assertTrue(all(solid.values()))
        matcap = look.enabled({"type": "SOLID", "light": "MATCAP", "count": 5})
        self.assertFalse(matcap["world"])
        self.assertTrue(matcap["name"])
        wire = look.enabled({"type": "WIREFRAME", "light": "STUDIO", "count": 0})
        self.assertEqual([k for k, v in wire.items() if v], ["xray", "floor"])
        material = look.enabled({"type": "MATERIAL", "light": "STUDIO", "count": 8})
        self.assertEqual([k for k, v in material.items() if v], ["name", "floor"])

    def test_every_choice_has_a_label_and_the_tab_has_an_icon(self):
        for options in (look.TYPES, look.LIGHTS, look.COLORS, look.EFFECTS):
            self.assertTrue(all(key and label for key, label in options))
        self.assertIn("Look", UTILITIES)
        self.assertTrue(glyphs.triangles("look"))
        self.assertEqual(len(glyphs.triangles("look")) % 3, 0)


class LookLayout(unittest.TestCase):
    def build(self, **look_state):
        state = {"mode": "OBJECT", "can_edit": True, "page": "Look", "tabs": ("Object",),
                 "look": {"type": "SOLID", "light": "MATCAP", "color": "SINGLE", "world": False,
                          "cavity": True, "outline": False, "xray": False, "floor": True,
                          "name": "clay_brown.exr", "index": 0, "count": 27, **look_state}}
        return frame_layout.layout(state)

    def test_the_page_fits_the_panel_without_overlaps(self):
        for kind in ("WIREFRAME", "SOLID", "MATERIAL"):
            built = self.build(type=kind)
            self.assertIsNone(overlapping(built.items), kind)
            for item in built.items:
                self.assertTrue(-panel.WIDTH / 2.0 <= item.rect[0] < item.rect[2]
                                <= panel.WIDTH / 2.0, item.key)

    def test_the_page_has_every_control_and_marks_the_current_choice(self):
        items = {item.key: item for item in self.build().items}
        for key in ("look:type:SOLID", "look:light:MATCAP", "look:color:SINGLE", "look:world",
                    "look:step:-1", "look:step:1", "look:fx:cavity", "look:fx:outline",
                    "look:fx:xray", "look:fx:floor", "look:reset"):
            self.assertIn(key, items)
        self.assertTrue(items["look:type:SOLID"].on)
        self.assertFalse(items["look:type:WIREFRAME"].on)
        self.assertTrue(items["look:light:MATCAP"].on)
        self.assertTrue(items["look:color:SINGLE"].on)
        self.assertTrue(items["look:fx:cavity"].on)
        self.assertFalse(items["look:fx:outline"].on)
        self.assertEqual(items["look-name"].label, "Clay Brown  1/27")

    def test_what_does_not_apply_is_disabled(self):
        items = {item.key: item for item in self.build(type="WIREFRAME", count=0, name=None).items}
        for key in ("look:light:MATCAP", "look:color:SINGLE", "look:world", "look:fx:cavity",
                    "look:fx:outline", "look:step:1", "look:step:-1"):
            self.assertFalse(items[key].enabled, key)
        for key in ("look:type:SOLID", "look:fx:xray", "look:fx:floor", "look:reset"):
            self.assertTrue(items[key].enabled, key)
        matcap = {item.key: item for item in self.build().items}
        self.assertFalse(matcap["look:world"].enabled)

    def test_without_a_look_the_page_says_so(self):
        built = frame_layout.layout({"mode": "OBJECT", "page": "Look", "tabs": ("Object",)})
        self.assertEqual([item.label for item in built.items if item.key == "hint"],
                         ["Look is not available here"])


if __name__ == "__main__":
    unittest.main()
