import unittest

from vrmodeler.core import mathx, voxel

CELL = 0.01
WORLD = {"origin": (0.0, 0.0, 0.0), "cell": ((CELL, 0.0, 0.0), (0.0, CELL, 0.0), (0.0, 0.0, CELL))}


def view(center, **grid):
    return dict(WORLD, center=center, **grid)


def extent(coords, axis):
    values = [point[axis] for point in coords]
    return min(values), max(values)


class VoxelTextTests(unittest.TestCase):
    def test_sizes_are_in_millimetres_below_a_centimetre_and_in_centimetres_above(self):
        self.assertEqual(voxel.length_text(0.0005), "0.5 mm")
        self.assertEqual(voxel.length_text(0.0056), "5.6 mm")
        self.assertEqual(voxel.length_text(0.012), "1.2 cm")
        self.assertEqual(voxel.length_text(0.1), "10.0 cm")

    def test_face_counts_are_short(self):
        self.assertEqual(voxel.faces_text(950.0), "950")
        self.assertEqual(voxel.faces_text(4446.0), "4.4k")
        self.assertEqual(voxel.faces_text(47600.0), "48k")
        self.assertEqual(voxel.faces_text(2.5e6), "2.5M")

    def test_the_label_has_the_faces_only_when_they_are_known(self):
        self.assertEqual(voxel.label(0.005, 47600.0), "Voxel 5.0 mm  ~48k faces")
        self.assertEqual(voxel.label(0.005, None), "Voxel 5.0 mm")


class LatticeTests(unittest.TestCase):
    def lattice(self, center, **grid):
        lines, cell = voxel.segments(view(center, **grid))
        return lines[1], cell[1]

    def test_it_has_five_cells_each_way_and_one_highlighted_voxel(self):
        lines, cell = self.lattice((0.123, -0.0449, 0.3))
        self.assertEqual(len(lines), 2 * 3 * 6 * 6)
        self.assertEqual(len(cell), 24)
        for axis in range(3):
            low, high = extent(lines, axis)
            self.assertAlmostEqual(high - low, 5 * CELL, places=9)
            low, high = extent(cell, axis)
            self.assertAlmostEqual(high - low, CELL, places=9)

    def test_the_highlighted_voxel_holds_the_anchor_and_sits_on_the_grid(self):
        center = (0.123, -0.0449, 0.3)
        _, cell = self.lattice(center)
        for axis, value in enumerate(center):
            low, high = extent(cell, axis)
            self.assertLessEqual(low, value)
            self.assertGreaterEqual(high, value)
        self.assertAlmostEqual(extent(cell, 0)[0], 0.115, places=9)
        self.assertAlmostEqual(extent(cell, 1)[0], -0.045, places=9)

    def test_the_lattice_stays_put_inside_a_voxel_and_jumps_one_cell_out_of_it(self):
        first, _ = self.lattice((0.121, 0.0, 0.0))
        same, _ = self.lattice((0.1249, 0.0, 0.0))
        moved, _ = self.lattice((0.1251, 0.0, 0.0))
        self.assertEqual(first, same)
        self.assertAlmostEqual(extent(moved, 0)[0] - extent(first, 0)[0], CELL, places=9)

    def test_the_grid_follows_a_rotated_and_stretched_object(self):
        cell = ((0.0, 0.02, 0.0), (-0.03, 0.0, 0.0), (0.0, 0.0, 0.01))
        lines, box = self.lattice((0.5, 0.5, 0.5), cell=cell, origin=(0.5, 0.5, 0.5))
        edges = {round(mathx.length(mathx.sub(box[i], box[i + 1])), 9) for i in range(0, 24, 2)}
        self.assertEqual(edges, {0.02, 0.03, 0.01})
        self.assertAlmostEqual(extent(lines, 0)[1] - extent(lines, 0)[0], 5 * 0.03, places=9)
        self.assertAlmostEqual(extent(lines, 1)[1] - extent(lines, 1)[0], 5 * 0.02, places=9)

    def test_the_lattice_is_depth_tested_and_the_voxel_is_always_visible(self):
        lattice, cell = voxel.segments(view((0.0, 0.0, 0.0)))
        self.assertTrue(lattice[2])
        self.assertFalse(cell[2])
        self.assertLess(lattice[3], cell[3])


if __name__ == "__main__":
    unittest.main()
