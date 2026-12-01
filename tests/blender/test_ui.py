import ast
import os
import unittest

import bl
from bl import bpy
from vrmodeler.blender import runtime, ui
from vrmodeler.blender.sources import SimSource


def icons_used():
    found = set()
    for name in ("ui.py", "operators.py"):
        path = os.path.join(bl.ROOT, "vrmodeler", "blender", name)
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "icon":
                if isinstance(node.value, ast.Constant):
                    found.add(node.value.value)
    return found


class UiTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        bl.register()

    def tearDown(self):
        bl.unregister()

    def test_icons_exist(self):
        valid = bpy.types.UILayout.bl_rna.functions["operator"].parameters["icon"].enum_items.keys()
        used = icons_used()
        self.assertTrue(used)
        self.assertEqual(sorted(used - set(valid)), [])

    def test_status_lines(self):
        self.assertEqual(ui.status_lines(None, None), ["Idle"])
        current = runtime.start(SimSource(), record=False)
        current.tick()
        lines = ui.status_lines(runtime.current_view(), current)
        self.assertEqual(lines[0], "sim: running")
        runtime.stop("done")
        self.assertEqual(ui.status_lines(None, current), ["Last run: sim, done"])

    def test_operators_registered(self):
        for name in ("simulate", "replay", "stop", "open_recordings", "copy_recording_path"):
            self.assertTrue(hasattr(bpy.ops.vrmodeler, name))
        self.assertTrue(hasattr(bpy.types, "VRMODELER_PT_main"))


if __name__ == "__main__":
    unittest.main()
