import unittest

import fakes

from vrmodeler.core import lens
from vrmodeler.core.session import Session


def brush(side="right", state="ready", radius=0.04, center=(0.0, 1.0, 0.0)):
    return {"side": side, "state": state, "radius": radius, "center": center}


def zone(**changes):
    data = {"key": ("Head", 100, 200), "version": 3, "time": 10.0, "wanted": 0.1,
            "center": (0.0, 0.0, 0.0), "reach": 0.16, "effective": 0.1}
    data.update(changes)
    return data


class LensSizes(unittest.TestCase):
    def test_only_the_known_sizes_are_kept(self):
        for size in lens.SIZE_KEYS:
            self.assertEqual(lens.clean(size), size)
        for bad in (None, "huge", 3, True, ["small"], ""):
            self.assertEqual(lens.clean(bad), "off", bad)

    def test_the_size_cycles_through_off_small_medium_large(self):
        seen = ["off"]
        for _ in range(4):
            seen.append(lens.next_size(seen[-1]))
        self.assertEqual(seen, ["off", "small", "medium", "large", "off"])
        self.assertEqual(lens.next_size("garbage"), "small")

    def test_the_radius_follows_the_brush(self):
        self.assertAlmostEqual(lens.radius(0.04, "small"), 0.06)
        self.assertAlmostEqual(lens.radius(0.04, "medium"), 0.1)
        self.assertAlmostEqual(lens.radius(0.04, "large"), 0.16)
        for bad in (0.04, None, "x", True, float("nan"), float("inf"), -1.0):
            self.assertEqual(lens.radius(bad, "off"), 0.0)
        for bad in (None, "x", True, float("nan"), float("inf"), -1.0):
            self.assertEqual(lens.radius(bad, "large"), 0.0, bad)

    def test_every_size_has_a_label_and_a_factor(self):
        self.assertEqual([label for _, label in lens.SIZES], ["Off", "Small", "Medium", "Large"])
        self.assertEqual(set(lens.FACTORS), set(lens.SIZE_KEYS) - {"off"})
        self.assertEqual(lens.label("medium"), "Medium")
        self.assertEqual(lens.label("nope"), "Off")


class LensTargets(unittest.TestCase):
    def test_nothing_is_drawn_when_the_lens_is_off_or_missing(self):
        self.assertEqual(lens.targets({"brushes": [brush()]}), [])
        self.assertEqual(lens.targets({"lens": "off", "brushes": [brush()]}), [])
        self.assertEqual(lens.targets({"lens": "medium"}), [])

    def test_each_brush_on_the_mesh_gets_its_own_lens(self):
        view = {"lens": "medium", "brushes": [brush("right", "active"), brush("left", "ready", 0.02)]}
        found = lens.targets(view)
        self.assertEqual([(t["side"], t["state"]) for t in found],
                         [("right", "active"), ("left", "ready")])
        self.assertAlmostEqual(found[0]["radius"], 0.1)
        self.assertAlmostEqual(found[1]["radius"], 0.05)
        self.assertEqual(found[0]["center"], (0.0, 1.0, 0.0))

    def test_a_brush_that_misses_the_mesh_or_has_no_size_is_skipped(self):
        view = {"lens": "large", "brushes": [brush(state="miss"), brush("left", radius=0.0),
                                             brush("left", radius=None)]}
        self.assertEqual(lens.targets(view), [])


class LensRebuilds(unittest.TestCase):
    KEY = ("Head", 100, 200)

    def stale(self, current, **kwargs):
        args = {"key": self.KEY, "version": 3, "center": (0.0, 0.0, 0.0), "wanted": 0.1,
                "now": 10.0}
        args.update(kwargs)
        return lens.stale(current, args["key"], args["version"], args["center"], args["wanted"],
                          args["now"])

    def test_there_is_always_a_first_build(self):
        self.assertTrue(self.stale(None))

    def test_nothing_changed_means_nothing_to_do(self):
        self.assertFalse(self.stale(zone(), now=99.0))

    def test_another_mesh_or_a_new_topology_rebuilds_at_once(self):
        self.assertTrue(self.stale(zone(), key=("Other", 100, 200)))
        self.assertTrue(self.stale(zone(), key=("Head", 101, 200)))
        self.assertTrue(self.stale(zone(), key=("Head", 100, 201)))

    def test_a_clearly_different_size_rebuilds_and_a_tiny_one_does_not(self):
        self.assertTrue(self.stale(zone(), wanted=0.2))
        self.assertTrue(self.stale(zone(), wanted=0.05))
        self.assertFalse(self.stale(zone(), wanted=0.1 * (1 + lens.RADIUS_TOLERANCE / 2)))

    def test_the_tip_can_move_inside_the_covered_area_without_a_rebuild(self):
        inside = (lens.MARGIN - 1.0) * 0.1 * 0.9
        self.assertFalse(self.stale(zone(), center=(inside, 0.0, 0.0), now=50.0))
        self.assertTrue(lens.covers(zone(), (inside, 0.0, 0.0), 0.1))

    def test_leaving_the_covered_area_rebuilds_after_a_short_pause(self):
        far = (0.1, 0.0, 0.0)
        self.assertFalse(lens.covers(zone(), far, 0.1))
        self.assertFalse(self.stale(zone(time=10.0), center=far, now=10.0 + lens.MOVE_INTERVAL / 2))
        self.assertTrue(self.stale(zone(time=10.0), center=far, now=10.0 + lens.MOVE_INTERVAL))

    def test_changes_to_the_mesh_wait_for_the_slower_pause(self):
        self.assertFalse(self.stale(zone(time=10.0), version=4, now=10.0 + lens.CHANGE_INTERVAL / 2))
        self.assertTrue(self.stale(zone(time=10.0), version=4, now=10.0 + lens.CHANGE_INTERVAL))

    def test_a_lens_squeezed_by_the_edge_budget_covers_with_its_smaller_radius(self):
        small = zone(reach=0.05, effective=0.03)
        self.assertTrue(lens.covers(small, (0.015, 0.0, 0.0), 0.1))
        self.assertFalse(lens.covers(small, (0.03, 0.0, 0.0), 0.1))


class LensInTheView(unittest.TestCase):
    def test_the_view_carries_the_saved_size(self):
        scene = fakes.FakeScene()
        scene.preferences = {"lens": "large"}
        self.assertEqual(Session(scene).view()["lens"], "large")

    def test_a_new_install_starts_with_the_lens_off(self):
        self.assertEqual(Session(fakes.FakeScene()).view()["lens"], "off")


if __name__ == "__main__":
    unittest.main()
