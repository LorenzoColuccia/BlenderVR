import math
import unittest
from unittest import mock

from bl import bpy
from shapekit import counts, sculpt_target, volume

from vrmodeler.blender import knife_ops, shape_ops
from vrmodeler.blender.scene import BlenderScene

FORWARD = (0.0, 1.0, 0.0)
CAP = math.pi * 0.4 ** 2 * (3 * 0.5 - 0.4) / 3.0


def upright(x, low=-0.6, high=0.6, count=30, y=-1.0):
    return [(x, y, low + (high - low) * i / count) for i in range(count + 1)]


def loop(radius, count=40, y=-1.0):
    return [(radius * math.cos(2.0 * math.pi * i / count), y,
             radius * math.sin(2.0 * math.pi * i / count)) for i in range(count + 1)]


def meshes():
    return sorted(o.name for o in bpy.data.objects if o.type == "MESH")


class KnifeTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()
        self.whole = volume(self.obj)

    def tearDown(self):
        shape_ops.sweep()

    def piece(self, text):
        return bpy.data.objects[text.split(" + ")[1]]

    def test_a_straight_stroke_cuts_the_object_in_two_closed_pieces(self):
        done, text, steps = knife_ops.apply(upright(0.1), FORWARD, 1.0)
        self.assertEqual((done, steps), (True, 1), text)
        piece = self.piece(text)
        self.assertEqual(meshes(), ["Clay", "Clay.001"])
        self.assertEqual(shape_ops.open_edges(self.obj.data), 0)
        self.assertEqual(shape_ops.open_edges(piece.data), 0)
        sizes = sorted((volume(self.obj), volume(piece)))
        self.assertAlmostEqual(sum(sizes) / self.whole, 1.0, delta=0.002)
        self.assertAlmostEqual(sizes[0] / CAP, 1.0, delta=0.03)

    def test_the_original_stays_in_sculpt_mode_and_the_new_piece_is_selected(self):
        done, text, _ = knife_ops.apply(upright(0.1), FORWARD, 1.0)
        self.assertTrue(done, text)
        piece = self.piece(text)
        self.assertEqual((self.obj.mode, piece.mode), ("SCULPT", "OBJECT"))
        self.assertTrue(piece.select_get())
        self.assertIs(bpy.context.view_layer.objects.active, self.obj)
        self.assertEqual(list(piece.users_collection), list(self.obj.users_collection))
        self.assertEqual(shape_ops.sweep(), None)

    def test_a_closed_loop_cuts_out_what_it_encloses(self):
        done, text, steps = knife_ops.apply(loop(0.2), FORWARD, 1.0)
        self.assertEqual((done, steps), (True, 1), text)
        core = self.piece(text)
        expected = 4.0 / 3.0 * math.pi * (0.5 ** 3 - (0.25 - 0.04) ** 1.5)
        self.assertAlmostEqual(volume(core) / expected, 1.0, delta=0.05)
        self.assertAlmostEqual((volume(core) + volume(self.obj)) / self.whole, 1.0, delta=0.002)

    def test_modifiers_other_than_the_cut_stay_on_both_pieces(self):
        mod = self.obj.modifiers.new("Smooth", "SMOOTH")
        done, text, _ = knife_ops.apply(upright(0.1), FORWARD, 1.0)
        self.assertTrue(done, text)
        self.assertEqual([m.name for m in self.obj.modifiers], [mod.name])
        self.assertEqual([m.name for m in self.piece(text).modifiers], [mod.name])
        self.assertTrue(self.piece(text).modifiers[0].show_viewport)

    def test_a_beam_that_misses_or_swallows_the_object_changes_nothing(self):
        start = counts(self.obj)
        for points in (upright(2.0), upright(-2.0)):
            self.assertEqual(knife_ops.apply(points, FORWARD, 1.0),
                             (False, "The beam does not cross the object", 0))
        self.assertEqual(counts(self.obj), start)
        self.assertEqual(meshes(), ["Clay"])
        self.assertEqual([m for m in bpy.data.meshes if m.users == 0], [])

    def test_a_curve_that_cannot_be_used_says_so(self):
        self.assertEqual(knife_ops.apply(upright(0.1, -0.01, 0.01, 2), FORWARD, 1.0),
                         (False, "Draw a longer curve", 0))
        self.assertEqual(meshes(), ["Clay"])

    def test_refusals_leave_everything_as_it_was_and_cost_no_undo_step(self):
        start, stroke = counts(self.obj), upright(0.1)
        with mock.patch.object(knife_ops, "MAX_FACES", 10):
            self.assertEqual(knife_ops.apply(stroke, FORWARD, 1.0),
                             (False, "Too many faces for the Knife", 0))
        self.obj.shape_key_add(name="Basis")
        self.assertEqual(knife_ops.apply(stroke, FORWARD, 1.0),
                         (False, "Shape keys are not supported", 0))
        self.obj.shape_key_remove(self.obj.data.shape_keys.key_blocks[0])
        twin = bpy.data.objects.new("Twin", self.obj.data)
        bpy.context.scene.collection.objects.link(twin)
        self.assertEqual(knife_ops.apply(stroke, FORWARD, 1.0),
                         (False, "Mesh is shared with another object", 0))
        bpy.data.objects.remove(twin)
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(self.obj.data)
        bmesh.ops.delete(bm, geom=bm.faces[:1], context="FACES_ONLY")
        bm.to_mesh(self.obj.data)
        bm.free()
        self.assertEqual(knife_ops.apply(stroke, FORWARD, 1.0),
                         (False, "Mesh is not closed", 0))
        self.assertEqual(meshes(), ["Clay"])
        self.assertEqual(counts(self.obj), (start[0], start[1] - 1))

    def test_outside_sculpt_mode_it_needs_sculpt_mode(self):
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertEqual(knife_ops.apply(upright(0.1), FORWARD, 1.0),
                         (False, "Knife needs Sculpt Mode", 0))

    def test_the_scene_marks_the_surface_changed(self):
        scene = BlenderScene.__new__(BlenderScene)
        with mock.patch("vrmodeler.blender.scene_modeling.changed") as changed, \
                mock.patch.object(knife_ops, "apply", return_value=(True, "ok", 1)) as apply:
            self.assertEqual(scene.knife_cut([(0.0, 0.0, 0.0)], FORWARD, 2.0), (True, "ok", 1))
        apply.assert_called_once_with([(0.0, 0.0, 0.0)], FORWARD, 2.0)
        changed.assert_called_once_with()

    def test_the_volume_of_a_closed_mesh_is_found(self):
        self.assertAlmostEqual(knife_ops.volume(self.obj.data) / self.whole, 1.0, places=5)
        self.assertEqual(knife_ops.volume(bpy.data.meshes.new("empty")), 0.0)


if __name__ == "__main__":
    unittest.main()
