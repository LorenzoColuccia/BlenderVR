import math
import unittest

from bl import bpy
from shapekit import volume

from vrmodeler.blender import object_ops, place_ops, primitive_mesh, shape_ops
from vrmodeler.blender.scene import BlenderScene

LEVEL = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
TURNED = ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))


def cube(name, x=0.0, size=1.0):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(x, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    return obj


def names():
    return sorted(o.name for o in bpy.data.objects)


class PrimitiveMeshTests(unittest.TestCase):
    def test_every_shape_has_a_triangle_mesh_and_planes_are_open(self):
        for kind in object_ops.PRIMITIVES:
            points, triangles = primitive_mesh.mesh(kind)
            self.assertEqual(points.shape[1], 3, kind)
            self.assertEqual(triangles.shape[1], 3, kind)
            self.assertLess(int(triangles.max()), len(points), kind)
            self.assertEqual(primitive_mesh.closed(kind), kind != "plane")

    def test_the_shapes_fit_in_the_same_unit_box_as_the_ones_blender_adds(self):
        for kind, (name, sizes) in object_ops.PRIMITIVES.items():
            before = set(bpy.data.objects)
            getattr(bpy.ops.mesh, name)(location=(0.0, 0.0, 0.0), **sizes(1.0))
            obj = next(o for o in bpy.data.objects if o not in before)
            points, _ = primitive_mesh.mesh(kind)
            for axis in range(3):
                self.assertAlmostEqual(float(points[:, axis].max() - points[:, axis].min()),
                                       obj.dimensions[axis], places=3, msg=kind)
            bpy.data.objects.remove(obj, do_unlink=True)

    def test_an_unknown_shape_has_no_mesh(self):
        self.assertIsNone(primitive_mesh.mesh("teapot"))


class PlaceAddTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = BlenderScene()

    def test_add_puts_the_shape_where_the_ghost_is_with_the_size_asked(self):
        done, text, _ = self.scene.place_shape("cylinder", "add", (1.0, 2.0, 3.0), LEVEL, 0.4)
        self.assertTrue(done, text)
        obj = bpy.context.view_layer.objects.active
        self.assertEqual(tuple(round(v, 4) for v in obj.location), (1.0, 2.0, 3.0))
        self.assertAlmostEqual(obj.dimensions[0], 0.4, places=4)
        self.assertAlmostEqual(obj.dimensions[2], 0.4, places=4)

    def test_add_at_the_world_origin_with_the_world_axes_leaves_it_straight_at_zero(self):
        done, text, _ = self.scene.place_shape("cone", "add", (0.0, 0.0, 0.0), LEVEL, 0.3)
        self.assertTrue(done, text)
        obj = bpy.context.view_layer.objects.active
        self.assertEqual(tuple(round(v, 6) for v in obj.location), (0.0, 0.0, 0.0))
        self.assertEqual(tuple(round(v, 6) for v in obj.rotation_euler), (0.0, 0.0, 0.0))

    def test_add_follows_the_turn_of_the_hand(self):
        self.scene.place_shape("cube", "add", (0.0, 0.0, 0.0), TURNED, 0.2)
        obj = bpy.context.view_layer.objects.active
        spin = obj.rotation_euler.to_matrix()
        self.assertAlmostEqual(spin[0][0], 0.0, places=4)
        self.assertAlmostEqual(abs(spin[1][0]), 1.0, places=4)

    def test_unknown_shapes_and_signs_are_refused(self):
        self.assertFalse(self.scene.place_shape("teapot", "add", (0, 0, 0), LEVEL, 0.2)[0])
        self.assertFalse(self.scene.place_shape("cube", "merge", (0, 0, 0), LEVEL, 0.2)[0])
        self.assertEqual(names(), [])

    def test_shapes_need_object_mode(self):
        cube("A")
        bpy.ops.object.mode_set(mode="EDIT")
        done, text, steps = self.scene.place_shape("cube", "add", (0, 0, 0), LEVEL, 0.2)
        bpy.ops.object.mode_set(mode="OBJECT")
        self.assertEqual((done, text, steps), (False, "Shapes need Object Mode", 0))


class PlaceSubtractTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = BlenderScene()

    def test_subtract_cuts_the_shape_out_of_the_object_it_crosses(self):
        target = cube("A", 0.0)
        done, text, _ = self.scene.place_shape("cube", "subtract", (0.5, 0.0, 0.0), LEVEL, 1.0)
        self.assertTrue(done, text)
        self.assertEqual(names(), ["A"])
        self.assertAlmostEqual(volume(target), 0.5, places=5)
        self.assertEqual(shape_ops.open_edges(target.data), 0)

    def test_subtract_with_a_turned_shape_uses_its_turn(self):
        target = cube("A", 0.0, size=2.0)
        self.scene.place_shape("cube", "subtract", (1.0, 0.0, 0.0), TURNED, 1.0)
        self.assertAlmostEqual(volume(target), 8.0 - 0.5, places=4)

    def test_subtract_respects_the_move_turn_and_scale_of_the_object(self):
        target = cube("A", 3.0)
        target.scale = (2.0, 2.0, 2.0)
        target.rotation_euler = (0.0, 0.0, math.radians(45.0))
        bpy.context.view_layer.update()
        done, text, _ = self.scene.place_shape("cube", "subtract", (3.0, 0.0, 0.0), LEVEL, 1.0)
        self.assertTrue(done, text)
        self.assertAlmostEqual(volume(target) * 8.0, 7.0, places=4)

    def test_subtract_cuts_every_object_the_shape_crosses(self):
        a, b = cube("A", 0.0), cube("B", 0.8)
        far = cube("Far", 9.0)
        done, text, _ = self.scene.place_shape("cube", "subtract", (0.5, 0.0, 0.0), LEVEL, 1.0)
        self.assertTrue(done, text)
        self.assertEqual(names(), ["A", "B", "Far"])
        self.assertAlmostEqual(volume(far), 1.0, places=5)
        self.assertAlmostEqual(volume(a), 0.5, places=5)
        self.assertAlmostEqual(volume(b), 0.3, places=5)

    def test_subtract_with_a_round_shape_makes_a_dent(self):
        target = cube("A", 0.0, size=2.0)
        done, text, _ = self.scene.place_shape("uv_sphere", "subtract", (1.0, 0.0, 0.0), LEVEL, 1.0)
        self.assertTrue(done, text)
        self.assertLess(volume(target), 8.0)
        self.assertGreater(volume(target), 8.0 - math.pi / 6.0 * 0.5 - 0.02)

    def test_subtract_where_nothing_is_says_so_and_changes_nothing(self):
        target = cube("A", 0.0)
        before = len(target.data.polygons)
        done, text, steps = self.scene.place_shape("cube", "subtract", (5.0, 0.0, 0.0), LEVEL, 1.0)
        self.assertEqual((done, text, steps), (False, "Nothing to subtract here", 0))
        self.assertEqual(len(target.data.polygons), before)

    def test_a_plane_cannot_subtract(self):
        cube("A", 0.0)
        done, text, _ = self.scene.place_shape("plane", "subtract", (0, 0, 0), LEVEL, 1.0)
        self.assertEqual((done, text), (False, "A plane cannot subtract"))

    def test_a_shape_that_swallows_the_object_leaves_it_alone(self):
        target = cube("A", 0.0)
        done, text, _ = self.scene.place_shape("cube", "subtract", (0, 0, 0), LEVEL, 3.0)
        self.assertEqual((done, text), (False, "The result would be empty"))
        self.assertAlmostEqual(volume(target), 1.0, places=5)

    def test_a_shared_mesh_is_refused(self):
        target = cube("A", 0.0)
        twin = target.copy()
        bpy.context.collection.objects.link(twin)
        twin.data = target.data
        done, text, _ = self.scene.place_shape("cube", "subtract", (0.5, 0.0, 0.0), LEVEL, 1.0)
        self.assertEqual((done, text), (False, "Mesh is shared with another object"))

    def test_an_open_mesh_is_refused(self):
        bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0.0, 0.0, 0.0))
        done, text, _ = self.scene.place_shape("cube", "subtract", (0.0, 0.0, 0.0), LEVEL, 1.0)
        self.assertEqual((done, text), (False, "A is not a closed mesh".replace("A", "Plane")))

    def test_no_helper_object_or_mesh_is_left_behind(self):
        cube("A", 0.0)
        meshes = len(bpy.data.meshes)
        self.scene.place_shape("cone", "subtract", (0.5, 0.0, 0.0), LEVEL, 0.6)
        self.assertEqual(names(), ["A"])
        self.assertEqual(len(bpy.data.meshes), meshes)

    def test_hidden_objects_are_not_cut(self):
        hidden = cube("Hidden", 0.0)
        hidden.hide_set(True)
        done, text, _ = self.scene.place_shape("cube", "subtract", (0.5, 0.0, 0.0), LEVEL, 1.0)
        self.assertEqual((done, text), (False, "Nothing to subtract here"))
        self.assertAlmostEqual(volume(hidden), 1.0, places=5)

    def test_world_shape_is_moved_turned_and_scaled(self):
        shape = place_ops.world_shape("cube", (1.0, 2.0, 3.0), TURNED, 2.0)
        xs = [v[0] for v in shape["vertices"]]
        self.assertAlmostEqual(min(xs), 0.0, places=5)
        self.assertAlmostEqual(max(xs), 2.0, places=5)
        self.assertEqual(len(shape["faces"]), 12)


if __name__ == "__main__":
    unittest.main()
