import time
import unittest

import fakes

from vrmodeler.core import controller_model, mathx

ORIGIN = (0.2, -0.1, 1.1)
LEVEL = mathx.q_look((0.0, 1.0, 0.0))


def hand(rotation=mathx.IDENTITY_Q, **values):
    return fakes.Hand(grip=(ORIGIN, rotation), active=True, **values)


def local(point, rotation=mathx.IDENTITY_Q, origin=ORIGIN, scale=1.0):
    back = mathx.q_rotate(mathx.q_conj(rotation), mathx.sub(point, origin))
    return mathx.mul(back, 1.0 / scale)


def points(batch, rotation=mathx.IDENTITY_Q, scale=1.0):
    return [local(p, rotation, scale=scale) for p in batch[0]]


def key(point):
    return tuple(round(v, 7) for v in point)


class ControllerModelTests(unittest.TestCase):
    def test_a_batch_is_solid_triangles_with_one_opaque_colour_per_vertex(self):
        positions, colors, solid = controller_model.batch(hand(), "right")
        self.assertTrue(solid)
        self.assertEqual(len(positions), len(colors))
        self.assertEqual(len(positions) % 3, 0)
        self.assertGreater(len(positions), 300)
        self.assertEqual({c[3] for c in colors}, {1.0})
        for index in range(0, len(colors), 3):
            self.assertEqual(colors[index], colors[index + 1])
            self.assertEqual(colors[index], colors[index + 2])

    def test_the_body_is_a_flat_disc_with_a_stick_and_two_buttons_on_top(self):
        found = points(controller_model.batch(hand(), "right"))
        radius = controller_model.BODY["radius"]
        base = controller_model.BODY["base"]
        top = base + controller_model.BODY["height"]
        self.assertAlmostEqual(min(p[1] for p in found), base)
        self.assertLess(max(p[0] ** 2 + (p[2] - controller_model.BODY["at"][1]) ** 2 for p in found),
                        (radius + 1e-9) ** 2)
        raised = [p for p in found if p[1] > top + 1e-9]
        self.assertGreater(len(raised), 0)
        self.assertAlmostEqual(max(p[1] for p in raised), top + controller_model.STICK["height"])
        self.assertLess(max(p[1] for p in found), top + 0.02)
        self.assertLess(controller_model.BODY["height"], radius / 2.0)

    def test_it_stays_within_a_few_centimetres_of_the_grip_and_follows_the_hand(self):
        batch = controller_model.batch(hand(), "left")
        self.assertLess(max(mathx.distance(p, ORIGIN) for p in batch[0]), 0.09)
        turned = mathx.q_from_axis_angle((0.0, 0.0, 1.0), 1.1)
        other = controller_model.batch(hand(turned), "left")
        for here, there in zip(points(batch), points(other, turned)):
            self.assertLess(mathx.distance(here, there), 1e-9)

    def test_the_size_follows_the_world_scale(self):
        small = controller_model.batch(hand(), "right", 1.0)
        big = controller_model.batch(hand(), "right", 2.5)
        for a, b in zip(points(small), points(big, scale=2.5)):
            self.assertLess(mathx.distance(a, b), 1e-9)
        self.assertGreater(max(mathx.distance(p, ORIGIN) for p in big[0]),
                           2.0 * max(mathx.distance(p, ORIGIN) for p in small[0]))

    def test_the_left_controller_is_the_mirror_of_the_right_one(self):
        right = {key(p) for p in points(controller_model.batch(hand(), "right"))}
        left = {key((-p[0], p[1], p[2])) for p in points(controller_model.batch(hand(), "left"))}
        self.assertEqual(right, left)
        flat = {key(p) for p in points(controller_model.batch(hand(), "right"))}
        self.assertNotEqual(flat, {key((-p[0], p[1], p[2])) for p in flat})

    def lowered(self, before, after):
        return [(a, b) for a, b in zip(points(before), points(after)) if mathx.distance(a, b) > 1e-9]

    def test_a_pressed_button_sinks_and_lights_up_and_the_other_stays(self):
        idle = controller_model.batch(hand(), "right")
        for name in ("a", "b"):
            down = controller_model.batch(hand(**{name: 1.0}), "right")
            moved = self.lowered(idle, down)
            self.assertGreater(len(moved), 0)
            self.assertTrue(all(abs(a[0] - b[0]) < 1e-12 and abs(a[2] - b[2]) < 1e-12 for a, b in moved))
            self.assertTrue(all(b[1] < a[1] for a, b in moved))
            lit = [i for i, (x, y) in enumerate(zip(idle[1], down[1])) if x != y]
            self.assertGreater(len(lit), 0)
            shade = max(down[1][i][0] / max(down[1][i][2], 1e-9) for i in lit)
            self.assertGreater(shade, 2.0)
        both = controller_model.batch(hand(a=1.0, b=1.0), "right")
        self.assertGreater(len(self.lowered(idle, both)), len(self.lowered(
            idle, controller_model.batch(hand(a=1.0), "right"))))

    def test_a_half_pressed_button_is_not_down_yet(self):
        idle = controller_model.batch(hand(), "right")
        half = controller_model.batch(hand(a=0.3), "right")
        self.assertEqual(self.lowered(idle, half), [])

    def test_the_stick_leans_toward_the_push_and_has_a_dead_zone(self):
        idle = controller_model.batch(hand(), "right")
        right = controller_model.batch(hand(stick=(1.0, 0.0)), "right")
        forward = controller_model.batch(hand(stick=(0.0, 1.0)), "right")
        tiny = controller_model.batch(hand(stick=(0.1, 0.0)), "right")
        self.assertEqual(self.lowered(idle, tiny), [])
        moved = self.lowered(idle, right)
        self.assertGreater(max(b[0] - a[0] for a, b in moved), 0.002)
        moved = self.lowered(idle, forward)
        self.assertLess(min(b[2] - a[2] for a, b in moved), -0.002)

    def test_a_stick_click_presses_the_stick_down(self):
        idle = controller_model.batch(hand(), "right")
        click = controller_model.batch(hand(stick_click=1.0), "right")
        moved = self.lowered(idle, click)
        self.assertGreater(len(moved), 0)
        self.assertTrue(all(b[1] < a[1] for a, b in moved))

    def test_the_shading_stays_between_the_ambient_and_the_full_colour(self):
        colors = controller_model.batch(hand(), "right")[1]
        self.assertGreater(len(set(colors)), 3)
        for c in colors:
            self.assertGreaterEqual(min(c[:3]), 0.0)
            self.assertLessEqual(max(c[:3]), 1.0)
        darkest = min(rgb[0] for rgb in (
            controller_model.BODY_RGB, controller_model.BUTTON_RGB, controller_model.STICK_RGB))
        self.assertGreaterEqual(min(c[0] for c in colors), controller_model.AMBIENT * darkest - 1e-9)
        self.assertAlmostEqual(min(c[0] for c in colors), controller_model.AMBIENT * darkest, places=3)

    def test_a_frame_costs_next_to_nothing(self):
        start = time.perf_counter()
        for _ in range(100):
            controller_model.batch(hand(stick=(0.5, 0.5), a=1.0), "left")
        self.assertLess((time.perf_counter() - start) / 100.0, 0.003)


if __name__ == "__main__":
    unittest.main()
