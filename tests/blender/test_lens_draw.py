import types
import unittest
from unittest import mock

import bl
from bl import bpy
from mathutils import Matrix

from vrmodeler.blender import draw, lens, shaderkit, surface
from vrmodeler.core import lens as rules

TIP = (4.0, -0.5, 0.0)


def view(size="medium", **brushes):
    items = [{"side": side, "center": center, "radius": 0.04, "state": state}
             for side, (center, state) in brushes.items()]
    return {"sculpt_target": "Ball", "lens": size, "brushes": items}


class DrawLogic(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.ball = bpy.data.objects["Ball"]
        bpy.context.view_layer.objects.active = self.ball
        bpy.ops.object.mode_set(mode="SCULPT")
        lens.STATE["zones"].clear()
        self.now = 100.0
        self.program = mock.MagicMock()
        self.batch = mock.MagicMock()
        self.built = []
        fake = mock.MagicMock()
        fake.state.viewport_get.return_value = (0, 0, 800, 600)
        fake.matrix.get_projection_matrix.return_value = Matrix.Identity(4)
        fake.matrix.get_model_view_matrix.return_value = Matrix.Identity(4)
        self.gpu = fake
        self.patches = [mock.patch.object(lens, "gpu", fake),
                        mock.patch.object(lens, "shader", lambda: self.program),
                        mock.patch.object(lens, "batch_for_shader", self.make_batch),
                        mock.patch.object(lens, "time",
                                          types.SimpleNamespace(perf_counter=lambda: self.now))]
        for patch in self.patches:
            patch.start()

    def tearDown(self):
        for patch in self.patches:
            patch.stop()
        lens.STATE["zones"].clear()

    def make_batch(self, program, kind, content, indices):
        self.built.append(len(indices))
        return self.batch

    def uniforms(self):
        return {call.args[0]: call.args[1] for call in self.program.uniform_float.call_args_list}

    def test_each_brush_gets_a_pass_with_the_lens_in_the_object_space(self):
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.program.bind.assert_called_once()
        self.batch.draw.assert_called_once_with(self.program)
        values = self.uniforms()
        self.assertEqual(values["ViewportSize"], (800.0, 600.0))
        self.assertEqual(values["LineWidth"], lens.LINE_WIDTH)
        self.assertEqual(values["DepthBias"], lens.DEPTH_BIAS)
        self.assertEqual(values["LineColor"], lens.LINE_COLOR)
        center = values["LensCenter"]
        self.assertAlmostEqual(center[1], -0.5, places=5)
        self.assertAlmostEqual(center[3], 0.1, places=5)
        self.assertEqual([tuple(row) for row in values["ModelViewProjection"]],
                         [tuple(row) for row in self.ball.matrix_world])
        self.gpu.state.face_culling_set.assert_called_with("NONE")

    def test_the_radius_given_to_the_shader_follows_the_object_scale(self):
        self.ball.scale = (2.0, 2.0, 2.0)
        bpy.context.view_layer.update()
        lens.draw(view(right=((4.0, -1.0, 0.0), "ready")), "XR")
        self.assertAlmostEqual(self.uniforms()["LensCenter"][3], 0.05, places=5)
        self.assertAlmostEqual(self.uniforms()["LensCenter"][1], -0.5, places=5)

    def test_an_active_stroke_pushes_the_lines_toward_the_eye(self):
        lens.draw(view(right=(TIP, "active")), "XR")
        self.assertAlmostEqual(self.uniforms()["DepthBias"], lens.DEPTH_BIAS * lens.ACTIVE_BIAS)

    def test_two_hands_make_two_lenses(self):
        lens.draw(view(right=(TIP, "ready"), left=((4.0, 0.5, 0.0), "ready")), "XR")
        self.assertEqual(self.program.bind.call_count, 2)
        self.assertEqual(sorted(lens.STATE["zones"]), ["left", "right"])

    def test_the_zone_is_built_once_and_rebuilt_only_for_a_good_reason(self):
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.now += 5.0
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.assertEqual(len(self.built), 1)
        surface.mark_changed()
        self.now += rules.CHANGE_INTERVAL * 2
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.assertEqual(len(self.built), 2)
        self.now += rules.MOVE_INTERVAL * 2
        lens.draw(view(right=((4.0, -0.5, 0.35), "ready")), "XR")
        self.assertEqual(len(self.built), 3)

    def test_a_small_move_keeps_the_same_zone(self):
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.now += 5.0
        lens.draw(view(right=((4.0, -0.5, 0.02), "ready")), "XR")
        self.assertEqual(len(self.built), 1)
        self.assertEqual(self.batch.draw.call_count, 2)

    def test_it_is_only_for_the_xr_view(self):
        lens.draw(view(right=(TIP, "ready")), "XR")
        lens.draw(view(right=(TIP, "ready")), "WINDOW")
        self.assertEqual(self.batch.draw.call_count, 1)
        self.assertEqual(lens.STATE["zones"], {})

    def test_turning_it_off_frees_the_zones(self):
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.assertEqual(len(lens.STATE["zones"]), 1)
        lens.draw(view("off", right=(TIP, "ready")), "XR")
        self.assertEqual(lens.STATE["zones"], {})
        self.assertEqual(self.batch.draw.call_count, 1)

    def test_a_brush_that_misses_keeps_the_zones_for_when_it_comes_back(self):
        lens.draw(view(right=(TIP, "ready")), "XR")
        lens.draw(view(right=(TIP, "miss")), "XR")
        self.assertEqual(len(lens.STATE["zones"]), 1)
        self.assertEqual(self.batch.draw.call_count, 1)

    def test_nothing_is_drawn_without_a_viewport_or_a_shader_or_in_object_mode(self):
        self.gpu.state.viewport_get.return_value = (0, 0, 0, 0)
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.gpu.state.viewport_get.return_value = (0, 0, 800, 600)
        with mock.patch.object(lens, "shader", lambda: None):
            lens.draw(view(right=(TIP, "ready")), "XR")
        with mock.patch.object(rules, "MAX_VERTICES", 10):
            lens.draw(view(right=(TIP, "ready")), "XR")
        bpy.ops.object.mode_set(mode="OBJECT")
        lens.draw(view(right=(TIP, "ready")), "XR")
        self.assertEqual(self.batch.draw.call_count, 0)
        self.program.bind.assert_not_called()

    def test_a_missing_object_is_ignored(self):
        lens.draw({"sculpt_target": "Gone", "lens": "large", "brushes": []}, "XR")
        lens.draw({"lens": "large"}, "XR")
        self.assertEqual(self.batch.draw.call_count, 0)


class ShaderFailure(unittest.TestCase):
    def test_a_shader_that_does_not_compile_switches_the_lens_off_once(self):
        saved = dict(lens.STATE)
        lens.STATE.update(shader=None, failed="")
        fake = mock.MagicMock()
        fake.shader.create_from_info.side_effect = RuntimeError("boom")
        try:
            with mock.patch.object(shaderkit, "gpu", fake):
                self.assertIsNone(lens.shader())
                self.assertIsNone(lens.shader())
            self.assertEqual(lens.STATE["failed"], "boom")
            self.assertEqual(fake.shader.create_from_info.call_count, 1)
        finally:
            lens.STATE.update(saved)


class Release(unittest.TestCase):
    def setUp(self):
        lens.STATE["zones"]["right"] = {"batch": object()}
        lens.STATE["shader"] = object()

    def tearDown(self):
        lens.STATE["zones"].clear()
        lens.STATE["shader"] = None

    def test_releasing_drops_the_zones_and_the_shader(self):
        lens.release()
        self.assertEqual(lens.STATE["zones"], {})
        self.assertIsNone(lens.STATE["shader"])

    def test_stopping_the_drawing_releases_the_lens(self):
        saved = dict(draw.PROVIDER)
        try:
            draw.disable()
        finally:
            draw.PROVIDER.update(saved)
        self.assertEqual(lens.STATE["zones"], {})
        self.assertIsNone(lens.STATE["shader"])


if __name__ == "__main__":
    unittest.main()
