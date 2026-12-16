import unittest
from unittest import mock

import bl
from bl import bpy
from shapekit import RADIUS, counts, sculpt_target, stamp, undoable, volume

from vrmodeler.blender import shape_ops
from vrmodeler.core import shapes

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)


class ShapeMirrorTests(unittest.TestCase):
    def setUp(self):
        self.obj = sculpt_target()

    def tearDown(self):
        shape_ops.sweep()

    def gain(self, mirror, center=(0.5, 0.0, 0.0)):
        obj = sculpt_target()
        obj.data.use_mirror_x = mirror
        before = volume(obj)
        self.assertTrue(shape_ops.apply(stamp("sphere", center), "add")[0])
        return obj, volume(obj) - before

    def cut(self, axes):
        obj = sculpt_target()
        for name in axes:
            setattr(obj.data, name, True)
        before = volume(obj)
        self.assertTrue(shape_ops.apply(stamp("cube", (0.3, 0.3, 0.3)), "subtract")[0])
        return obj, before - volume(obj)

    def test_mirror_axes_repeat_the_shape_on_the_other_sides(self):
        _, single = self.gain(False)
        obj, double = self.gain(True)
        self.assertAlmostEqual(double / single, 2.0, delta=0.05)
        xs = [v.co.x for v in obj.data.vertices]
        self.assertAlmostEqual(max(xs), -min(xs), places=4)
        self.assertEqual(shape_ops.apply(stamp("cube", (4.0, 0.3, 0.3)), "subtract")[1],
                         "Nothing to subtract here")
        _, one = self.cut(())
        obj, eight = self.cut(("use_mirror_x", "use_mirror_y", "use_mirror_z"))
        self.assertAlmostEqual(eight / one, 8.0, delta=0.4)
        self.assertEqual(shape_ops.open_edges(obj.data), 0)

    def test_the_mirror_plane_goes_through_the_object_origin(self):
        self.obj.location = (1.0, 0.0, 0.0)
        self.obj.data.use_mirror_x = True
        bpy.context.view_layer.update()
        self.assertTrue(shape_ops.apply(stamp("sphere", (1.5, 0.0, 0.0)), "add")[0])
        xs = [v.co.x for v in self.obj.data.vertices]
        self.assertAlmostEqual(max(xs), -min(xs), places=4)

    def test_a_mirrored_stroke_keeps_outward_faces(self):
        self.obj.data.use_mirror_x = True
        points = [(1.0, -0.3, 0.2), (1.0, 0.3, 0.2)]
        before = volume(self.obj)
        self.assertTrue(shape_ops.apply(shapes.build("cube", points, RIGHT, UP, RADIUS), "add")[0])
        capsule = (2.0 * RADIUS) ** 2 * (0.6 + 2.0 * RADIUS)
        self.assertAlmostEqual((volume(self.obj) - before) / (2.0 * capsule), 1.0, delta=0.05)

    def stroke_gain(self, points, mirror):
        obj = sculpt_target()
        obj.data.use_mirror_x = mirror
        before = volume(obj)
        shape = shapes.build("sphere", points, RIGHT, UP, 0.05)
        self.assertTrue(shape_ops.apply(shape, "add")[0])
        self.assertEqual(shape_ops.open_edges(obj.data), 0)
        return volume(obj) - before

    def test_a_stroke_over_the_mirror_plane_is_joined_with_its_own_mirror_image(self):
        over = [(-0.3, 0.0, 0.62), (0.3, 0.0, 0.62)]
        self.assertAlmostEqual(self.stroke_gain(over, True) / self.stroke_gain(over, False), 1.0,
                               delta=0.02)
        aslant = [(-0.1, 0.0, 0.58), (0.4, 0.1, 0.45)]
        single, both = self.stroke_gain(aslant, False), self.stroke_gain(aslant, True)
        self.assertTrue(1.2 * single < both <= 2.0 * single, (single, both))

    def test_a_ball_exactly_on_the_plane_is_not_counted_twice(self):
        _, single = self.gain(False, (0.0, 0.0, 0.5))
        obj, both = self.gain(True, (0.0, 0.0, 0.5))
        self.assertAlmostEqual(both / single, 1.0, delta=0.02)
        self.assertEqual(shape_ops.open_edges(obj.data), 0)

    def test_copies_that_stay_apart_are_one_step_and_overlapping_ones_go_in_turn(self):
        self.obj.data.use_mirror_x = True
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.3, 0.0, 0.4)), "add"), (True, None, 1))
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.05, 0.0, 0.5)), "add"), (True, None, 2))
        self.assertEqual(shape_ops.apply(stamp("sphere", (0.05, 0.0, -0.5)), "subtract"),
                         (True, None, 2))

    def test_every_applied_copy_is_one_undo_step(self):
        self.obj.data.use_mirror_x = True
        start = counts(self.obj)
        with mock.patch.object(shape_ops.mask_ops, "run", undoable):
            self.assertEqual(shape_ops.apply(stamp("sphere", (0.05, 0.0, 0.5)), "add"),
                             (True, None, 2))
        grown = counts(bpy.data.objects["Clay"])
        bpy.ops.ed.undo()
        middle = counts(bpy.data.objects["Clay"])
        self.assertNotIn(middle, (start, grown))
        bpy.ops.ed.undo()
        self.assertEqual(counts(bpy.data.objects["Clay"]), start)
        bpy.ops.ed.redo()
        bpy.ops.ed.redo()
        self.assertEqual(counts(bpy.data.objects["Clay"]), grown)
        shape_ops.sweep()
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay"})

    def test_a_copy_that_fails_after_another_went_in_is_reported_and_still_counted(self):
        self.obj.data.use_mirror_x = True
        real, calls = shape_ops.cut, []

        def flaky(obj, tool, operation, undo=True):
            calls.append(tool)
            return real(obj, tool, operation, undo) if len(calls) == 1 else False

        start = counts(self.obj)
        ball = stamp("sphere", (0.05, 0.0, 0.5))
        with mock.patch.object(shape_ops, "cut", flaky):
            self.assertEqual(shape_ops.apply(ball, "add"),
                             (True, "Only part of the Clay applied", 1))
        self.assertNotEqual(counts(self.obj), start)
        grown = counts(self.obj)
        with mock.patch.object(shape_ops, "cut", lambda *args: False):
            self.assertEqual(shape_ops.apply(ball, "add"), (False, "Clay failed", 0))
        self.assertEqual(counts(self.obj), grown)
        self.assertEqual(list(self.obj.modifiers), [])
        self.assertEqual({o.name for o in bpy.data.objects}, {"Clay"})
        self.assertEqual([m.name for m in bpy.data.meshes if m.name.startswith(shape_ops.PREFIX)], [])


if __name__ == "__main__":
    bl.register()
    unittest.main()
