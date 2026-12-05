import types
import unittest
from unittest import mock

import bl
from bl import bpy

from vrmodeler.blender import surface


class SurfaceCacheTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.cube = bpy.data.objects["Box"]
        bpy.context.view_layer.objects.active = self.cube
        self.now = 100.0
        self.built = []
        self.masked = False
        surface.STATE["cache"] = None
        clock = types.SimpleNamespace(perf_counter=lambda: self.now)
        self.patches = [mock.patch.object(surface, "time", clock),
                        mock.patch.object(surface, "rebuild", self.rebuild)]
        for patch in self.patches:
            patch.start()

    def tearDown(self):
        for patch in self.patches:
            patch.stop()
        surface.STATE["cache"] = None

    def rebuild(self, obj, cache, now):
        self.built.append(now)
        return {"key": (obj.name, 8, 6), "triangles": None, "batch": object(),
                "has_mask": self.masked, "version": surface.STATE["version"], "time": now}

    def wait(self, seconds):
        self.now += seconds

    def test_nothing_is_built_without_a_mask_a_cut_or_a_ring(self):
        cache = surface.current(self.cube, False)
        self.assertIsNone(cache["batch"])
        self.wait(surface.REFRESH * 3)
        self.assertIsNone(surface.current(self.cube, False)["batch"])
        self.assertEqual(self.built, [])

    def test_the_ring_builds_the_mesh_once_and_does_not_refresh_it_on_a_timer(self):
        cache = surface.current(self.cube, False, False, True)
        self.assertIsNotNone(cache["batch"])
        for _ in range(3):
            self.wait(surface.REFRESH * 2)
            surface.current(self.cube, False, False, True)
        self.assertEqual(len(self.built), 1)

    def test_a_placeholder_becomes_a_mesh_when_the_ring_is_needed(self):
        surface.current(self.cube, False)
        self.assertEqual(self.built, [])
        self.wait(0.01)
        self.assertIsNotNone(surface.current(self.cube, False, False, True)["batch"])
        self.assertEqual(len(self.built), 1)

    def test_changes_rebuild_after_the_pause_and_never_during_a_stroke(self):
        surface.current(self.cube, False, False, True)
        surface.mark_changed()
        self.wait(surface.MIN_REBUILD / 2)
        surface.current(self.cube, False, False, True)
        self.assertEqual(len(self.built), 1)
        self.wait(surface.MIN_REBUILD * 4)
        stale = surface.current(self.cube, False, True, True)
        self.assertEqual(len(self.built), 1)
        self.assertEqual(stale["version"], surface.STATE["version"] - 1)
        surface.current(self.cube, False, False, True)
        self.assertEqual(len(self.built), 2)
        self.assertEqual(surface.STATE["cache"]["version"], surface.STATE["version"])

    def test_a_mask_or_a_cut_keeps_the_periodic_refresh(self):
        self.masked = True
        surface.current(self.cube, False, False, True)
        self.wait(surface.REFRESH * 1.1)
        surface.current(self.cube, False, False, True)
        self.assertEqual(len(self.built), 2)
        self.masked = False
        surface.STATE["cache"] = None
        self.built.clear()
        surface.current(self.cube, True)
        self.wait(surface.REFRESH * 1.1)
        surface.current(self.cube, True)
        self.assertEqual(len(self.built), 2)

    def test_another_object_gets_its_own_mesh(self):
        surface.current(self.cube, False, False, True)
        ball = bpy.data.objects["Ball"]
        surface.current(ball, False, False, True)
        self.assertEqual(len(self.built), 2)
        self.assertEqual(surface.STATE["cache"]["key"][0], "Ball")


class SurfaceDrawGuardTests(unittest.TestCase):
    def test_drawing_does_nothing_without_a_sculpt_object(self):
        bl.reset_scene()
        self.assertIsNone(surface.draw({}, "XR"))
        self.assertIsNone(surface.draw({"sculpt_target": "Box"}, "XR"))
        self.assertIsNone(surface.draw({"sculpt_target": "Missing"}, "WINDOW"))


if __name__ == "__main__":
    unittest.main()
