import types
import unittest
from unittest import mock

import bl

from vrmodeler.blender import ring_shader, surface, surface_shader
from vrmodeler.core import ring_spec


class Program:
    def __init__(self, name):
        self.name = name
        self.uniforms = {}
        self.calls = []

    def bind(self):
        self.calls.append("bind")

    def uniform_float(self, key, value):
        self.uniforms[key] = value


class Batch:
    def __init__(self, log):
        self.log = log

    def draw(self, program):
        self.log.append(program.name)


def brush(sign, strength, state="ready"):
    return {"side": "right", "center": (0.1, 0.2, 0.3), "normal": (0.0, 0.0, 1.0), "radius": 0.05,
            "state": state, "sign": sign, "strength": strength}


class RingDrawTests(unittest.TestCase):
    def setUp(self):
        bl.reset_scene()
        self.log = []
        self.main, self.ring = Program("main"), Program("ring")
        self.ring_available = True
        obj = types.SimpleNamespace(mode="SCULPT", type="MESH", matrix_world="matrix",
                                    data=types.SimpleNamespace(vertices=[0] * 10))
        fake_bpy = types.SimpleNamespace(data=types.SimpleNamespace(
            objects=types.SimpleNamespace(get=lambda name: obj)))
        gpu = mock.MagicMock()
        cache = {"batch": Batch(self.log), "has_mask": False}
        self.patches = [
            mock.patch.object(surface, "bpy", fake_bpy), mock.patch.object(surface, "gpu", gpu),
            mock.patch.object(surface, "shader", lambda: self.main),
            mock.patch.object(surface, "ring_program",
                              lambda: self.ring if self.ring_available else None),
            mock.patch.object(surface, "current", lambda *args: cache),
            mock.patch.dict(surface.STATE, {"shader": self.main}),
            mock.patch.dict(surface.RING, {"shader": self.ring}),
        ]
        for patch in self.patches:
            patch.start()

    def tearDown(self):
        for patch in self.patches:
            patch.stop()

    def view(self, *brushes):
        return {"sculpt_target": "Blob", "brushes": list(brushes)}

    def test_a_ring_is_drawn_by_its_own_program_with_colour_and_halo(self):
        surface.draw(self.view(brush("subtract", 0.7)), "XR")
        self.assertEqual(self.log, ["ring"])
        self.assertEqual(self.ring.uniforms["RingColor"],
                         ring_spec.PALETTES["subtract"]["ready"] + (0.7,))
        self.assertEqual(self.ring.uniforms["RingCenter"], (0.1, 0.2, 0.3, 0.05))
        self.assertEqual(self.main.uniforms, {})

    def test_two_hands_draw_two_rings(self):
        surface.draw(self.view(brush("add", 0.5), brush(None, 0.5)), "XR")
        self.assertEqual(self.log, ["ring", "ring"])

    def test_an_active_stroke_gets_a_stronger_depth_bias(self):
        surface.draw(self.view(brush("add", 0.5)), "XR")
        ready = self.ring.uniforms["DepthBias"]
        surface.draw(self.view(brush("add", 0.5, "active")), "XR")
        self.assertGreater(self.ring.uniforms["DepthBias"], ready)

    def test_a_ready_ring_is_drawn_once_with_the_depth_test_on(self):
        surface.draw(self.view(brush("add", 0.5)), "XR")
        self.assertEqual(self.log, ["ring"])
        self.assertEqual(self.ring.uniforms["Xray"], 0.0)

    def test_an_active_ring_is_drawn_again_through_the_geometry_without_the_depth_test(self):
        calls = []
        self.ring.uniform_float = lambda key, value: calls.append((key, value))
        depth = surface.gpu.state.depth_test_set
        surface.draw(self.view(brush("add", 0.5, "active")), "XR")
        self.assertEqual(self.log, ["ring", "ring"])
        self.assertEqual([v for k, v in calls if k == "Xray"], [0.0, 1.0])
        modes = [call.args[0] for call in depth.call_args_list]
        self.assertEqual(modes, ["LESS_EQUAL", "NONE", "LESS_EQUAL"])

    def test_only_the_active_rings_get_the_second_pass(self):
        surface.draw(self.view(brush("add", 0.5, "active"), brush(None, 0.5)), "XR")
        self.assertEqual(self.log, ["ring", "ring", "ring"])

    def test_without_the_ring_program_nothing_is_drawn_and_nothing_breaks(self):
        self.ring_available = False
        surface.draw(self.view(brush("add", 0.5)), "XR")
        self.assertEqual(self.log, [])

    def test_mirrored_rings_are_drawn_after_the_real_one_with_the_marked_alpha(self):
        frame = {"origin": (0.0, 0.0, 0.0), "axes": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                                                      (0.0, 0.0, 1.0)),
                 "size": 0.5, "on": (True, False, False)}
        calls = []
        self.ring.uniform_float = lambda key, value: calls.append((key, value))
        view = dict(self.view(brush("add", 0.5)), mirror=frame)
        surface.draw(view, "XR")
        self.assertEqual(self.log, ["ring", "ring"])
        colors = [value for key, value in calls if key == "RingColor"]
        centers = [value for key, value in calls if key == "RingCenter"]
        self.assertGreater(colors[0][3], 0.0)
        self.assertEqual(colors[1][3], -colors[0][3])
        self.assertEqual(centers[1][0], -centers[0][0])

    def test_a_heavy_mesh_keeps_only_the_real_ring(self):
        frame = {"origin": (0.0, 0.0, 0.0), "axes": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                                                      (0.0, 0.0, 1.0)),
                 "size": 0.5, "on": (True, True, True)}
        heavy = surface.MIRROR_RING_MAX_VERTICES + 1
        surface.bpy.data.objects.get("x").data.vertices = [0] * heavy
        surface.draw(dict(self.view(brush("add", 0.5)), mirror=frame), "XR")
        self.assertEqual(self.log, ["ring"])

    def test_the_number_of_rings_is_capped_and_the_real_ones_stay(self):
        frame = {"origin": (0.0, 0.0, 0.0), "axes": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                                                      (0.0, 0.0, 1.0)),
                 "size": 0.5, "on": (True, True, True)}
        two = [brush("add", 0.5), dict(brush("subtract", 0.5), center=(0.3, 0.1, 0.2))]
        surface.draw(dict(self.view(*two), mirror=frame), "XR")
        self.assertEqual(len(self.log), 8)

    def test_the_window_never_draws_rings(self):
        surface.draw(self.view(brush("add", 0.5)), "WINDOW")
        self.assertEqual(self.log, [])


class ShaderSourceTests(unittest.TestCase):
    def test_the_ring_uniforms_are_not_in_the_mask_and_cut_shader(self):
        names = [name for _, name in surface_shader.UNIFORMS]
        for name in ("RingCenter", "RingColor"):
            self.assertNotIn(name, names)
            self.assertNotIn(name, surface_shader.FRAGMENT)
            self.assertIn(name, [item for _, item in ring_shader.UNIFORMS])

    def test_every_uniform_the_sources_read_is_declared(self):
        for module in (surface_shader, ring_shader):
            declared = {name for _, name in module.UNIFORMS}
            source = module.VERTEX + module.FRAGMENT
            for name in ("ObjectMatrix", "ViewProjectionMatrix", "CutPlane", "CutWidth", "CutEnabled",
                         "MaskStrength", "DepthBias", "RingCenter", "RingColor", "Xray"):
                if name in source:
                    self.assertIn(name, declared, (module.__name__, name))

    def test_push_constants_stay_small(self):
        sizes = {"MAT4": 64, "VEC4": 16, "FLOAT": 4}
        for module in (surface_shader, ring_shader):
            self.assertLessEqual(sum(sizes[kind] for kind, _ in module.UNIFORMS), 192)


if __name__ == "__main__":
    unittest.main()
