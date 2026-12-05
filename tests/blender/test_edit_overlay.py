import time
import unittest

import bl
import bmesh
from bl import bpy
from vrmodeler.blender import edit_overlay, history_ops
from vrmodeler.blender.scene import BlenderScene

DOWN = (0.0, 0.0, -1.0)
ABOVE = (0.0, 3.0, 5.0)


class FakeOp:
    def __init__(self):
        self.calls = 0

    def poll(self):
        return True

    def __call__(self):
        self.calls += 1


class EditOverlayTests(unittest.TestCase):
    def setUp(self):
        self.cube = bl.reset_scene()
        bpy.context.view_layer.objects.active = self.cube
        self.scene = BlenderScene()
        self.scene.set_mode("EDIT")
        self.now = [100.0]
        self.cost = 0.0
        self.builds = 0
        self.original = edit_overlay.mesh_arrays
        edit_overlay.mesh_arrays = self.counted
        edit_overlay.STATE.update(arrays=None, clock=lambda: self.now[0])

    def tearDown(self):
        edit_overlay.mesh_arrays = self.original
        edit_overlay.STATE.update(arrays=None, clock=time.perf_counter)
        if self.cube.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

    def counted(self, obj):
        self.builds += 1
        self.now[0] += self.cost
        return self.original(obj)

    def wait(self, seconds):
        self.now[0] += seconds
        edit_overlay.prepare("Box")

    def test_an_unchanged_mesh_is_rebuilt_only_after_the_long_interval(self):
        edit_overlay.prepare("Box")
        for _ in range(12):
            self.wait(0.5)
        self.assertEqual(self.builds, 1)
        self.wait(edit_overlay.FORCE_REFRESH)
        self.assertEqual(self.builds, 2)

    def test_a_selection_made_elsewhere_is_noticed_at_the_next_check(self):
        edit_overlay.prepare("Box")
        bm = bmesh.from_edit_mesh(self.cube.data)
        for vert in bm.verts:
            vert.select_set(False)
        bm.select_flush_mode()
        bmesh.update_edit_mesh(self.cube.data)
        self.wait(0.5)
        self.assertEqual(self.builds, 1)
        self.wait(edit_overlay.REFRESH)
        self.assertEqual(self.builds, 2)
        self.wait(edit_overlay.REFRESH)
        self.assertEqual(self.builds, 2)

    def test_changes_from_vr_are_rebuilt_no_faster_than_the_cost_allows(self):
        self.cost = 0.1
        edit_overlay.prepare("Box")
        edit_overlay.mark_changed()
        self.wait(0.0)
        self.assertEqual(self.builds, 1)
        self.wait(0.2)
        self.assertEqual(self.builds, 1)
        self.wait(0.2)
        self.assertEqual(self.builds, 2)
        self.cost = 0.0
        edit_overlay.mark_changed()
        self.wait(0.5)
        self.assertEqual(self.builds, 3)
        edit_overlay.mark_changed()
        self.wait(edit_overlay.MIN_REBUILD / 2)
        self.assertEqual(self.builds, 3)
        self.wait(edit_overlay.MIN_REBUILD)
        self.assertEqual(self.builds, 4)

    def test_counts_are_live_and_never_build_the_tree(self):
        bridge = self.scene.edit
        self.assertEqual(bridge.state()["counts"], (8, 8))
        self.scene.edit_select_all("DESELECT")
        self.assertEqual(bridge.state()["counts"], (0, 8))
        self.scene.set_select_mode(2)
        face = self.scene.edit.pick(ABOVE, DOWN)
        self.assertIsNotNone(bridge.tree)
        bridge.tree = None
        self.scene.edit_select(face, False)
        self.assertEqual(bridge.state()["counts"], (4, 8))
        self.scene.edit_begin("move", face, {"segments": 1})
        for step in range(5):
            self.scene.edit_update((0.0, 0.0, 0.05 * step))
            self.assertEqual(bridge.state()["counts"], (4, 8))
        self.scene.edit_end(True, "Move")
        self.assertIsNone(bridge.tree)

    def test_selecting_keeps_the_tree_but_geometry_changes_replace_it(self):
        bridge = self.scene.edit
        self.scene.set_select_mode(2)
        face = bridge.pick(ABOVE, DOWN)
        tree = bridge.tree
        self.scene.edit_select(face, False)
        self.scene.edit_select_all("DESELECT")
        self.scene.set_select_mode(0)
        self.scene.set_select_mode(2)
        self.assertIsNotNone(bridge.pick(ABOVE, DOWN))
        self.assertIs(bridge.tree, tree)
        self.scene.edit_select(face, False)
        self.assertFalse(self.scene.edit_op("subdivide"))
        self.assertIsNotNone(bridge.pick(ABOVE, DOWN))
        self.assertIsNot(bridge.tree, tree)

    def test_vr_undo_and_redo_refresh_the_overlay(self):
        edit_overlay.prepare("Box")
        before = (edit_overlay.version(), edit_overlay.geometry_version())
        undo, redo = FakeOp(), FakeOp()
        history_ops.run("undo", undo)
        history_ops.run("redo", redo)
        self.assertEqual((undo.calls, redo.calls), (1, 1))
        self.assertEqual(edit_overlay.version(), before[0] + 2)
        self.assertEqual(edit_overlay.geometry_version(), before[1] + 2)


if __name__ == "__main__":
    unittest.main()
