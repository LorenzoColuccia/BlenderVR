import unittest

from test_clay_tool import ClayBase, pen

from vrmodeler.core.undolog import Entry


class ChunkedEraseTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.tools.uniform = False
        self.tools.sign = "subtract"

    def test_subtracting_keeps_laying_chunks_along_the_path_as_one_undo_entry(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        for i in range(1, 9):
            self.step(1 + i, pen(i * radius * 0.5, trigger=0.9))
        item = self.session.view()["shapes"][0]
        self.assertEqual(item["state"], "active")
        self.assertEqual(len(item["points"]), 2)
        self.assertEqual(len(self.scene.shapes), 9)
        self.step(10, pen(4.0 * radius))
        self.assertEqual(len(self.scene.shapes), 9)
        xs = [v[0] for shape, _ in self.scene.shapes for v in shape["vertices"]]
        self.assertAlmostEqual(min(xs), -radius, places=6)
        self.assertAlmostEqual(max(xs), 4.0 * radius + radius, places=6)
        self.assertEqual((self.scene.commits, self.scene.remeshes), (1, 0))
        self.assertEqual(self.session.undo_log.last(), Entry("shape", 1))

    def test_each_chunk_starts_where_the_last_one_ended(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        for i in range(1, 4):
            self.step(1 + i, pen(i * radius, trigger=0.9))
        spans = [(min(v[0] for v in shape["vertices"]), max(v[0] for v in shape["vertices"]))
                 for shape, _ in self.scene.shapes[1:]]
        for k, (low, high) in enumerate(spans):
            self.assertAlmostEqual(low, k * radius - radius, places=6)
            self.assertAlmostEqual(high, (k + 1) * radius + radius, places=6)

    def test_a_very_long_stroke_keeps_a_bounded_number_of_points(self):
        radius = self.session.sculpt.radius
        self.step(0, pen(0.0))
        self.step(1.0, pen(0.0, trigger=0.9))
        for i in range(2, 1500):
            self.step(1.0 + i * 1e-5, pen(i * radius, trigger=0.9))
        self.assertLessEqual(len(self.session.shape.stroke["points"]), 450)
        self.step(2.0, pen(0.0))
        self.assertEqual(len(self.scene.shapes), 2)


if __name__ == "__main__":
    unittest.main()
