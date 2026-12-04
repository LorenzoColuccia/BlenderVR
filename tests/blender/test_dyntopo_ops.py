import unittest
from unittest import mock

from bl import bpy
from colorkit import sphere

from vrmodeler.blender import aim_cache, dyntopo_ops, mask_ops, multires_ops
from vrmodeler.blender.scene import BlenderScene


def mean_edge(obj):
    mesh = obj.data
    lengths = [(mesh.vertices[a].co - mesh.vertices[b].co).length
               for a, b in (edge.vertices for edge in mesh.edges)]
    return sum(lengths) / len(lengths)


class DyntopoOpsTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.settings = bpy.context.scene.tool_settings.sculpt

    def tearDown(self):
        if mask_ops.dyntopo_on(self.obj):
            mask_ops.run(bpy.ops.sculpt.dynamic_topology_toggle)

    def test_without_a_sculpt_object_everything_says_so(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertIsNone(dyntopo_ops.state())
        self.assertEqual(dyntopo_ops.toggle(), (False, dyntopo_ops.NO_OBJECT, 0))
        self.assertFalse(dyntopo_ops.set_method("BRUSH"))
        self.assertFalse(dyntopo_ops.set_edge(0.01))
        self.assertFalse(dyntopo_ops.set_percent(10.0))

    def test_the_state_of_a_fresh_scene(self):
        state = dyntopo_ops.state()
        self.assertFalse(state["on"])
        self.assertEqual(state["method"], "RELATIVE")
        self.assertAlmostEqual(state["edge"], 1.0 / 3.0, places=5)
        self.assertEqual(state["percent"], 25.0)
        self.assertIsNone(state["faces"])

    def test_switching_on_picks_a_method_and_an_edge_that_will_not_wreck_the_mesh(self):
        self.assertEqual(dyntopo_ops.toggle(), (True, None, 1))
        self.assertTrue(mask_ops.dyntopo_on(self.obj))
        self.assertEqual(self.settings.detail_type_method, "CONSTANT")
        self.assertAlmostEqual(dyntopo_ops.state()["edge"], mean_edge(self.obj), delta=1e-4)
        self.assertGreater(dyntopo_ops.state()["faces"], 0.0)

    def test_an_edge_the_user_chose_is_kept_the_next_time(self):
        dyntopo_ops.toggle()
        dyntopo_ops.set_edge(0.02)
        self.assertEqual(dyntopo_ops.toggle(), (True, None, 1))
        self.assertFalse(mask_ops.dyntopo_on(self.obj))
        self.assertEqual(dyntopo_ops.toggle(), (True, None, 1))
        self.assertAlmostEqual(dyntopo_ops.state()["edge"], 0.02, places=5)

    def test_a_method_the_user_chose_is_kept_too(self):
        dyntopo_ops.set_method("BRUSH")
        dyntopo_ops.toggle()
        self.assertEqual(self.settings.detail_type_method, "BRUSH")
        self.assertIsNone(dyntopo_ops.state()["faces"])

    def test_switching_off_gives_the_mesh_back_unchanged_when_nothing_was_sculpted(self):
        count = len(self.obj.data.vertices)
        dyntopo_ops.toggle()
        self.assertEqual(dyntopo_ops.toggle(), (True, None, 1))
        self.assertFalse(mask_ops.dyntopo_on(self.obj))
        self.assertEqual(len(self.obj.data.vertices), count)

    def test_a_multires_or_shape_keys_stop_it_before_blender_half_does_it(self):
        self.obj.shape_key_add(name="Basis")
        self.assertEqual(dyntopo_ops.toggle(), (False, dyntopo_ops.NO_KEYS, 0))
        self.assertFalse(mask_ops.dyntopo_on(self.obj))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.assertTrue(multires_ops.subdivide("subdivide")[0])
        self.assertEqual(dyntopo_ops.toggle(), (False, mask_ops.WITH_MULTIRES, 0))
        self.assertFalse(mask_ops.dyntopo_on(self.obj))

    def test_when_blender_says_yes_but_nothing_changed_it_is_reported(self):
        with mock.patch.object(mask_ops, "run", return_value=True):
            self.assertEqual(dyntopo_ops.toggle(), (False, dyntopo_ops.FAILED, 0))
        with mock.patch.object(mask_ops, "run", return_value=False):
            self.assertEqual(dyntopo_ops.toggle(), (False, dyntopo_ops.FAILED, 0))

    def test_the_methods_and_the_two_sizes(self):
        self.assertTrue(dyntopo_ops.set_method("BRUSH"))
        self.assertEqual(dyntopo_ops.state()["method"], "BRUSH")
        self.assertFalse(dyntopo_ops.set_method("RELATIVE"))
        self.assertEqual(dyntopo_ops.state()["method"], "BRUSH")
        self.assertTrue(dyntopo_ops.set_edge(0.004))
        self.assertAlmostEqual(self.settings.constant_detail_resolution, 250.0, places=2)
        self.assertTrue(dyntopo_ops.set_percent(40.0))
        self.assertEqual(self.settings.detail_percent, 40.0)
        dyntopo_ops.set_percent(1000.0)
        self.assertEqual(self.settings.detail_percent, 100.0)
        dyntopo_ops.set_percent(0.0)
        self.assertEqual(self.settings.detail_percent, 0.5)

    def test_a_tiny_edge_does_not_blow_up_the_setting(self):
        dyntopo_ops.set_edge(0.0)
        self.assertLess(dyntopo_ops.edge_length(self.settings), 1e-3)
        self.assertGreater(dyntopo_ops.edge_length(self.settings), 0.0)

    def test_the_scene_hands_over_and_adds_the_state_only_in_sculpt_mode(self):
        scene = BlenderScene()
        self.assertFalse(scene.panel_state()["dyntopo"]["on"])
        self.assertTrue(scene.dyntopo_method("CONSTANT"))
        self.assertTrue(scene.dyntopo_edge(0.01))
        self.assertTrue(scene.dyntopo_percent(30.0))
        self.assertEqual(scene.dyntopo_toggle(), (True, None, 1))
        self.assertTrue(scene.panel_state()["dyntopo"]["on"])
        scene.dyntopo_toggle()
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertNotIn("dyntopo", scene.panel_state())


class WhileOnTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.obj = sphere()
        self.assertTrue(dyntopo_ops.toggle()[0])

    def tearDown(self):
        if mask_ops.dyntopo_on(self.obj):
            mask_ops.run(bpy.ops.sculpt.dynamic_topology_toggle)

    def test_the_tools_that_read_the_mesh_say_to_turn_it_off(self):
        from shapekit import stamp

        from vrmodeler.blender import boolean_ops, deform_ops, knife_ops, shape_ops
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.5, 0.0, 0.0)), "add"),
                         (False, mask_ops.WITH_DYNTOPO, 0))
        self.assertEqual(knife_ops.problem(self.obj), mask_ops.WITH_DYNTOPO)
        self.assertEqual(boolean_ops.problem(self.obj, True), mask_ops.WITH_DYNTOPO)
        self.assertFalse(deform_ops.usable(self.obj))
        self.assertEqual(deform_ops.refusal(self.obj), mask_ops.WITH_DYNTOPO)
        self.assertEqual(mask_ops.voxel_remesh(), (False, mask_ops.WITH_DYNTOPO))

    def test_colour_and_multires_say_so_too(self):
        from vrmodeler.blender import color_ops
        self.assertEqual(color_ops.fill(), (False, mask_ops.WITH_DYNTOPO, 0))
        self.assertEqual(color_ops.pick((2.0, 0.0, 0.0), (-1.0, 0.0, 0.0)), (None, mask_ops.WITH_DYNTOPO))
        self.assertEqual(multires_ops.subdivide("subdivide"), (False, mask_ops.WITH_DYNTOPO, 0))
        self.assertIsNone(mask_ops.multires_of(self.obj))

    def test_the_aim_cache_is_left_to_blender_because_the_mesh_data_is_stale(self):
        self.assertFalse(aim_cache.usable(self.obj))
        dyntopo_ops.toggle()
        self.assertTrue(aim_cache.usable(self.obj))

    def test_a_multires_is_reported_before_dyntopo_when_both_are_there(self):
        self.assertEqual(mask_ops.not_flat(self.obj), mask_ops.WITH_DYNTOPO)
        with mock.patch.object(mask_ops, "multires_of", return_value=object()):
            self.assertEqual(mask_ops.not_flat(self.obj), mask_ops.WITH_MULTIRES)


if __name__ == "__main__":
    unittest.main()
