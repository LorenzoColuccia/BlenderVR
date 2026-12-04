import math
import unittest

import fakes

from vrmodeler.core import mathx, placement, shortcuts

POSES = (((0.0, 0.0, 0.0), mathx.IDENTITY_Q),
         ((0.3, -0.4, 1.1), mathx.q_from_axis_angle((0.0, 0.0, 1.0), 0.7)),
         ((-0.2, 0.5, 0.9), mathx.q_from_axis_angle(mathx.normalize((1.0, 2.0, 3.0)), 2.1)))
GRIPS = tuple(fakes.hand_at(loc, rot).grip for loc, rot in POSES)


def relative(grip, pose):
    local = mathx.pose_mul(mathx.pose_inv(grip), (pose[0], pose[1]))
    return local[0], local[1]


class PlacementMath(unittest.TestCase):
    def test_defaults_sit_inside_their_limits(self):
        for name, _, default, low, high, step in placement.FIELDS:
            self.assertLessEqual(low, default)
            self.assertLessEqual(default, high)
            self.assertGreater(step, 0.0)
        self.assertEqual(placement.clean(None), placement.DEFAULTS)
        self.assertEqual(placement.clean([1, 2]), placement.DEFAULTS)

    def test_clean_clamps_numbers_and_ignores_the_rest(self):
        values = placement.clean({"depth": 5, "height": "x", "side": True, "tilt": float("nan"),
                                  "size": 0.1, "bogus": 3})
        self.assertEqual(values["depth"], 0.30)
        self.assertEqual(values["height"], placement.DEFAULTS["height"])
        self.assertEqual(values["side"], placement.DEFAULTS["side"])
        self.assertEqual(values["tilt"], placement.DEFAULTS["tilt"])
        self.assertEqual(values["size"], 0.7)
        self.assertNotIn("bogus", values)

    def test_nudge_steps_clamps_and_snaps_to_the_grid(self):
        values = dict(placement.DEFAULTS)
        placement.nudge(values, "depth", 1)
        self.assertAlmostEqual(values["depth"], 0.12)
        placement.nudge(values, "depth", -1)
        placement.nudge(values, "depth", -1)
        self.assertAlmostEqual(values["depth"], 0.08)
        for _ in range(40):
            placement.nudge(values, "depth", 1)
            placement.nudge(values, "tilt", -1)
            placement.nudge(values, "size", 1)
        self.assertEqual((values["depth"], values["tilt"], values["size"]), (0.30, -45.0, 1.3))
        off_grid = {**placement.DEFAULTS, "side": 0.103}
        placement.nudge(off_grid, "side", 1)
        self.assertAlmostEqual(off_grid["side"], 0.11)
        before = dict(values)
        placement.nudge(values, "bogus", 1)
        self.assertEqual(values, before)

    def test_text_labels(self):
        self.assertEqual(placement.text("depth", 0.10), "+10 cm")
        self.assertEqual(placement.text("height", 0.0), "0 cm")
        self.assertEqual(placement.text("side", -0.05), "-5 cm")
        self.assertEqual(placement.text("tilt", -15.0), "-15 deg")
        self.assertEqual(placement.text("tilt", 0.0), "0 deg")
        self.assertEqual(placement.text("turn", 15.0), "+15 deg")
        self.assertEqual(placement.text("turn", -10.0), "-10 deg")
        self.assertEqual(placement.text("turn", 0.0), "0 deg")
        self.assertEqual(placement.text("size", 1.05), "105%")
        self.assertEqual(placement.text("gaze", 30.0), "30 deg")
        self.assertEqual(placement.text("gaze", 0.0), "off")

    def test_gaze_angle_starts_at_thirty_degrees_and_can_be_turned_off(self):
        self.assertEqual(placement.DEFAULTS["gaze"], 30.0)
        self.assertEqual(placement.LIMITS["gaze"], (0.0, 60.0, 5.0))
        values = dict(placement.DEFAULTS)
        for _ in range(8):
            placement.nudge(values, "gaze", -1)
        self.assertEqual(values["gaze"], 0.0)
        placement.nudge(values, "gaze", 1)
        self.assertEqual(values["gaze"], 5.0)
        self.assertEqual(placement.clean({"depth": 0.1})["gaze"], 30.0)

    def test_centre_is_the_point_facing_looks_from(self):
        pose = placement.mount(GRIPS[1], placement.DEFAULTS, 1.0)
        height = placement.REFERENCE_HEIGHT
        middle = placement.centre(pose, height)
        normal = mathx.q_rotate(pose[1], (0.0, 0.0, 1.0))
        eye = mathx.add(middle, mathx.mul(normal, 0.5))
        self.assertAlmostEqual(placement.facing(pose, height, eye), 1.0)
        self.assertLess(mathx.distance(middle, mathx.sub(pose[0], mathx.mul(
            mathx.q_rotate(pose[1], (0.0, 1.0, 0.0)), height / 2.0))), 1e-9)

    def test_mount_is_rigid_whatever_the_controller_does(self):
        values = {**placement.DEFAULTS, "side": 0.03, "height": -0.02, "tilt": 15.0, "turn": -20.0}
        reference = relative(GRIPS[0], placement.mount(GRIPS[0], values, 1.0))
        for grip in GRIPS[1:]:
            pose = placement.mount(grip, values, 1.0)
            there = relative(grip, pose)
            self.assertLess(mathx.distance(there[0], reference[0]), 1e-9)
            self.assertLess(mathx.q_angle(there[1], reference[1]), 1e-6)
            self.assertEqual(pose[2], 1.0)

    def test_default_mount_is_behind_the_palm(self):
        origin, rot, unit = placement.mount(GRIPS[0], placement.DEFAULTS, 1.0)
        normal = mathx.q_rotate(rot, (0.0, 0.0, 1.0))
        up = mathx.q_rotate(rot, (0.0, 1.0, 0.0))
        right = mathx.q_rotate(rot, (1.0, 0.0, 0.0))
        for found, wanted in ((normal, (1.0, 0.0, 0.0)), (up, (0.0, 0.0, -1.0)),
                              (right, (0.0, -1.0, 0.0))):
            self.assertLess(mathx.distance(found, wanted), 1e-9)
        centre = mathx.sub(origin, mathx.mul(up, placement.REFERENCE_HEIGHT / 2.0))
        self.assertLess(mathx.distance(centre, (-0.10, 0.0, 0.0)), 1e-9)
        self.assertEqual(unit, 1.0)

    def test_turn_spins_the_panel_about_its_own_vertical_axis_and_is_off_by_default(self):
        self.assertEqual(placement.DEFAULTS["turn"], 0.0)
        self.assertEqual(placement.LIMITS["turn"], (-45.0, 45.0, 5.0))
        base = placement.mount(GRIPS[1], placement.DEFAULTS, 1.0)
        turned = placement.mount(GRIPS[1], {**placement.DEFAULTS, "turn": 20.0}, 1.0)
        self.assertLess(mathx.distance(base[0], turned[0]), 1e-9)
        up = mathx.q_rotate(base[1], (0.0, 1.0, 0.0))
        self.assertLess(mathx.distance(mathx.q_rotate(turned[1], (0.0, 1.0, 0.0)), up), 1e-9)
        self.assertAlmostEqual(math.degrees(mathx.q_angle(base[1], turned[1])), 20.0, places=4)
        right = mathx.q_rotate(base[1], (1.0, 0.0, 0.0))
        normal = mathx.q_rotate(turned[1], (0.0, 0.0, 1.0))
        self.assertAlmostEqual(mathx.dot(normal, right), math.sin(math.radians(20.0)), places=6)

    def test_turn_comes_after_the_tilt_so_the_two_do_not_fight(self):
        leaned = placement.mount(GRIPS[2], {**placement.DEFAULTS, "tilt": 25.0}, 1.0)
        both = placement.mount(GRIPS[2], {**placement.DEFAULTS, "tilt": 25.0, "turn": 30.0}, 1.0)
        self.assertLess(mathx.distance(leaned[0], both[0]), 1e-9)
        self.assertLess(mathx.distance(mathx.q_rotate(leaned[1], (0.0, 1.0, 0.0)),
                                       mathx.q_rotate(both[1], (0.0, 1.0, 0.0))), 1e-9)
        self.assertAlmostEqual(math.degrees(mathx.q_angle(leaned[1], both[1])), 30.0, places=4)

    def test_saved_positions_without_turn_still_load(self):
        values = placement.clean({"depth": 0.12, "tilt": 10})
        self.assertEqual(values["turn"], 0.0)
        self.assertEqual(values["tilt"], 10.0)

    def test_each_field_moves_the_panel_the_way_it_says(self):
        base = placement.mount(GRIPS[0], placement.DEFAULTS, 1.0)
        up = mathx.q_rotate(base[1], (0.0, 1.0, 0.0))
        right = mathx.q_rotate(base[1], (1.0, 0.0, 0.0))
        normal = mathx.q_rotate(base[1], (0.0, 0.0, 1.0))
        for name, value, axis in (("height", 0.05, up), ("side", 0.04, right),
                                  ("depth", 0.20, mathx.mul(normal, -1.0))):
            moved = placement.mount(GRIPS[0], {**placement.DEFAULTS, name: value}, 1.0)
            shift = mathx.sub(moved[0], base[0])
            wanted = mathx.mul(axis, value - placement.DEFAULTS[name])
            self.assertLess(mathx.distance(shift, wanted), 1e-9)
            self.assertLess(mathx.q_angle(moved[1], base[1]), 1e-9)
        leaned = placement.mount(GRIPS[0], {**placement.DEFAULTS, "tilt": 20.0}, 1.0)
        lean_normal = mathx.q_rotate(mathx.q_mul(mathx.q_conj(base[1]), leaned[1]), (0.0, 0.0, 1.0))
        self.assertAlmostEqual(lean_normal[1], math.sin(math.radians(20.0)))
        big = placement.mount(GRIPS[0], {**placement.DEFAULTS, "size": 1.2}, 1.0)
        self.assertEqual(big[2], 1.2)
        self.assertLess(mathx.distance(big[0], mathx.add(base[0], mathx.mul(
            up, placement.REFERENCE_HEIGHT / 2.0 * 0.2))), 1e-9)

    def test_world_scale_scales_the_offsets_and_the_panel(self):
        small = placement.mount(GRIPS[0], placement.DEFAULTS, 1.0)
        large = placement.mount(GRIPS[0], placement.DEFAULTS, 2.0)
        self.assertLess(mathx.distance(large[0], mathx.mul(small[0], 2.0)), 1e-9)
        self.assertEqual(large[2], 2.0)

    def test_facing_and_the_two_thresholds(self):
        pose = placement.mount(GRIPS[0], placement.DEFAULTS, 1.0)
        height = placement.REFERENCE_HEIGHT
        self.assertAlmostEqual(placement.facing(pose, height, (0.5, 0.0, 0.0)), 1.0)
        self.assertAlmostEqual(placement.facing(pose, height, (-0.8, 0.0, 0.0)), -1.0)
        self.assertAlmostEqual(placement.facing(pose, height, (-0.1, 0.6, 0.0)), 0.0)
        self.assertFalse(placement.front(False, 0.05))
        self.assertTrue(placement.front(False, 0.2))
        self.assertTrue(placement.front(True, 0.05))
        self.assertFalse(placement.front(True, -0.01))


class PlacementPreferences(unittest.TestCase):
    def test_round_trip_and_saving(self):
        saved = []
        prefs = shortcuts.Preferences({"placement": {"depth": 0.2, "tilt": 99}}, saved.append)
        self.assertEqual(prefs.placement["depth"], 0.2)
        self.assertEqual(prefs.placement["tilt"], 45.0)
        self.assertEqual(sorted(prefs.to_dict()["placement"]), sorted(placement.NAMES))
        prefs.nudge("depth", 1)
        self.assertAlmostEqual(saved[-1]["placement"]["depth"], 0.22)
        prefs.reset_placement()
        self.assertEqual(saved[-1]["placement"], placement.DEFAULTS)
        again = shortcuts.Preferences(saved[-1])
        self.assertEqual(again.placement, placement.DEFAULTS)
        self.assertEqual(shortcuts.Preferences({"placement": "oops"}).placement,
                         placement.DEFAULTS)


if __name__ == "__main__":
    unittest.main()
