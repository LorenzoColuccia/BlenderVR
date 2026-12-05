import contextlib
import io
import os
import unittest

import bl
from bl import bpy
from vrmodeler.blender import actionmap, draw, edit_overlay, runtime
from vrmodeler.blender.scene import BlenderScene
from vrmodeler.blender.sources import ReplaySource, SimSource, XrSource
from vrmodeler.core import mathx, recording


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        bl.register()

    def tearDown(self):
        bl.unregister()

    def drive_sim(self):
        source = SimSource()
        current = runtime.start(source, record=True)
        sim = source.sim
        head = (mathx.ORIGIN, mathx.IDENTITY_Q)
        sim.point(head, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        steps = [(None, False), (None, True), ((1.0, 0.0, 0.0), True),
                 ((1.0, 0.0, 0.0), True), ((1.0, 0.0, 0.0), False)]
        for origin, pressed in steps:
            if origin is not None:
                sim.point(head, origin, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
            sim.set_button("trigger", pressed)
            self.assertIsNotNone(current.tick())
        runtime.stop("test done")
        return current

    def test_sim_grab_moves_object_and_records(self):
        current = self.drive_sim()
        self.assertEqual(current.session.errors, 0)
        self.assertTrue(mathx.distance(bl.location("Box"), (1.0, 3.0, 0.0)) < 1e-6)
        self.assertEqual(current.session.commands.history[-1]["name"], "object.set_poses")
        self.assertEqual(BlenderScene().selected(), ["Box"])
        self.assertTrue(os.path.exists(current.path))
        self.assertIsNone(current.tick())
        rec = recording.read(current.path)
        self.assertEqual(rec.header["source"], "sim")
        self.assertEqual(len(rec.frames), 5)
        self.assertEqual([c["name"] for c in rec.commands], ["select.only", "object.set_poses"])
        self.assertIn("Box", [o["name"] for o in rec.header["scene"]])

    def test_replay_reproduces_sim_session(self):
        path = self.drive_sim().path
        bl.reset_scene()
        rec = recording.read(path)
        runtime.start(ReplaySource(rec, realtime=False), record=False)
        current = runtime.run_ticks(100)
        self.assertFalse(current.active)
        self.assertEqual(current.status, "finished")
        self.assertTrue(mathx.distance(bl.location("Box"), (1.0, 3.0, 0.0)) < 1e-6)

    def test_errors_are_counted_and_stop_runtime(self):
        source = SimSource()
        current = runtime.start(source, record=True)
        current.session.tools.append(None)
        runtime.run_ticks(50)
        self.assertFalse(current.active)
        self.assertEqual(current.session.errors, 21)
        self.assertIn("NoneType", current.session.last_error)
        rec = recording.read(current.path)
        self.assertEqual(len(rec.errors), 4)
        self.assertEqual(rec.notes[-1]["k"], "summary")

    def test_overlay_errors_keep_the_session_alive_and_do_not_flood_the_log(self):
        current = runtime.start(SimSource(), record=True)
        original = edit_overlay.prepare

        def broken(name):
            raise ValueError("overlay boom")

        edit_overlay.prepare = broken
        printed = io.StringIO()
        try:
            with contextlib.redirect_stdout(printed):
                runtime.run_ticks(60)
        finally:
            edit_overlay.prepare = original
        self.assertTrue(current.active)
        self.assertEqual(current.session.errors, 60)
        self.assertEqual(printed.getvalue().count("ValueError: overlay boom"), 3)
        runtime.stop("test done")
        self.assertEqual(len(recording.read(current.path).errors), 3)

    def test_draw_error_list_stays_bounded(self):
        draw.ERRORS.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            for number in range(500):
                draw.note_error("panel", ValueError(f"object {number}"))
        self.assertLessEqual(len(draw.ERRORS), draw.MAX_DRAW_ERRORS + 1)
        self.assertEqual(sum(draw.ERRORS.values()), 500)
        draw.ERRORS.clear()

    def test_xr_source_without_session(self):
        source = XrSource("no XR session state")
        self.assertIsNone(source.read(bpy.context))
        self.assertFalse(source.finished)
        source.created -= 1000.0
        self.assertIsNone(source.read(bpy.context))
        self.assertTrue(source.finished)
        self.assertEqual(source.notes(), ["controller actions: no XR session state"])
        self.assertEqual(actionmap.build(bpy.context), "no XR session state")
        self.assertFalse(actionmap.activate(bpy.context))

    def test_view_and_draw_provider(self):
        source = SimSource()
        runtime.start(source, record=False)
        runtime.current().tick()
        view = draw.current()
        self.assertEqual(view["kind"], "sim")
        self.assertEqual(view["status"], "running")
        self.assertEqual(len(draw.HANDLES), 3)
        runtime.stop()
        self.assertIsNone(draw.current())

    def test_navigator_without_session(self):
        self.assertIsNone(XrSource().navigator.get())
        XrSource().navigator.set(((1.0, 0.0, 0.0), mathx.IDENTITY_Q, 1.0))
        low, high = XrSource().navigator.limits()
        self.assertLess(low, high)

    def test_stopping_gives_the_blender_base_pose_back(self):
        settings = bpy.context.window_manager.xr_session_settings
        settings.base_scale = 2.5
        source = XrSource()
        source.navigator.set_base((0.0, -0.8, 0.5), 0.0)
        self.assertEqual(settings.base_scale, 1.0)
        runtime.start(source, record=False)
        runtime.stop()
        self.assertEqual(settings.base_scale, 2.5)

    def test_unregister_clears_handlers(self):
        bl.unregister()
        self.assertEqual(draw.HANDLES, [])
        self.assertNotIn(runtime.on_xr_start, bpy.app.handlers.xr_session_start_pre)
        bl.register()


if __name__ == "__main__":
    unittest.main()
