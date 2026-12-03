import random
import unittest

import bl
from shapekit import RIGHT, UP, sculpt_target

from vrmodeler.blender import shape_ops
from vrmodeler.core import mathx, shapes, toolstate


def wander(rng, radius, steps):
    point = mathx.normalize([rng.uniform(-1.0, 1.0) for _ in range(3)])
    heading = mathx.normalize([rng.uniform(-1.0, 1.0) for _ in range(3)])
    points = [tuple(0.5 * c for c in point)]
    for _ in range(steps):
        heading = mathx.normalize([h + rng.uniform(-0.6, 0.6) for h in heading])
        points.append(tuple(p + 0.8 * radius * h for p, h in zip(points[-1], heading)))
    return points


class ShapeSeriesTests(unittest.TestCase):
    def tearDown(self):
        shape_ops.sweep()

    def test_wandering_strokes_one_after_the_other_always_apply_and_keep_the_mesh_closed(self):
        for seed, mirror in ((1, False), (2, False), (3, True)):
            rng = random.Random(seed)
            obj = sculpt_target()
            obj.data.use_mirror_x = mirror
            for index in range(10):
                radius = rng.uniform(0.03, 0.08)
                kind = rng.choice(toolstate.SHAPE_KINDS)
                sign = "add" if rng.random() < 0.6 else "subtract"
                shape = shapes.build(kind, wander(rng, radius, rng.randint(1, 60)), RIGHT, UP, radius)
                done, note, _ = shape_ops.apply(shape, sign)
                self.assertTrue(done, (seed, index, kind, sign, note))
                self.assertEqual(shape_ops.open_edges(obj.data), 0, (seed, index))


if __name__ == "__main__":
    bl.register()
    unittest.main()
