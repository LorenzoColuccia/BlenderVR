import unittest

import fakes
from vrmodeler.core import mathx, panel
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session

HEAD = ((0.0, -0.5, 1.5), mathx.IDENTITY_Q)
WRIST = (0.0, 0.0, 1.2)


def palm_toward(target, amount=1.0):
    to_target = mathx.normalize(mathx.sub(target, WRIST))
    away = mathx.normalize(mathx.cross(to_target, (1.0, 0.0, 0.0)))
    direction = mathx.normalize(mathx.add(mathx.mul(to_target, amount),
                                          mathx.mul(away, (1.0 - amount * amount) ** 0.5)))
    return fakes.hand_at(WRIST, rot=mathx.q_between((1.0, 0.0, 0.0), direction))


def palm_away():
    return fakes.hand_at(WRIST, rot=mathx.q_between((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))


def pointer_at(target, trigger=0.0):
    start = (0.3, -0.4, 1.3)
    direction = mathx.normalize(mathx.sub(target, start))
    return fakes.hand_at(start, rot=mathx.q_look(direction), trigger=trigger)


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 1.0
        self.session = Session(self.scene)

    def step(self, t, left=None, right=None):
        frame = Frame(t=t, head=HEAD, left=left or fakes.Hand(), right=right or fakes.Hand())
        return self.session.step(frame)

    def item_point(self, key):
        data = self.session.view()["panel"]
        item = next(i for i in data["items"] if i.key == key)
        x = (item.rect[0] + item.rect[2]) / 2.0
        y = (item.rect[1] + item.rect[3]) / 2.0
        return self.world(data, (x, y))

    def world(self, data, local):
        origin, rot, scale = data["pose"]
        return mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))

    def click(self, t, key, left):
        target = self.item_point(key)
        self.step(t, left, pointer_at(target, trigger=1.0))
        self.step(t + 1, left, pointer_at(target))

    def test_left_b_toggles_panel_and_is_not_undo(self):
        hand = palm_away()
        self.step(0, hand)
        self.assertIsNone(self.session.view()["panel"])
        hand.b = 1.0
        self.step(1, hand)
        self.assertIsNotNone(self.session.view()["panel"])
        self.assertEqual(self.session.undo_watch.seen, 0)
        hand.b = 0.0
        self.step(2, hand)
        hand.b = 1.0
        self.step(3, hand)
        self.assertIsNone(self.session.view()["panel"])

    def test_wrist_turn_with_hysteresis_and_squeeze_block(self):
        self.step(0, palm_toward(HEAD[0], 0.6))
        self.assertIsNone(self.session.view()["panel"])
        self.step(1, palm_toward(HEAD[0], 0.9))
        data = self.session.view()["panel"]
        self.assertIsNotNone(data)
        normal = mathx.q_rotate(data["pose"][1], (0.0, 0.0, 1.0))
        self.assertGreater(mathx.dot(normal, mathx.normalize(mathx.sub(HEAD[0], WRIST))), 0.99)
        self.assertGreater(data["pose"][0][2], WRIST[2])
        self.step(2, palm_toward(HEAD[0], 0.6))
        self.assertIsNotNone(self.session.view()["panel"])
        self.step(3, palm_toward(HEAD[0], 0.3))
        self.assertIsNone(self.session.view()["panel"])
        squeezing = palm_toward(HEAD[0], 1.0)
        squeezing.squeeze = 1.0
        self.step(4, squeezing)
        self.assertIsNone(self.session.view()["panel"])

    def test_pointing_at_a_brush_selects_it_without_sculpting(self):
        left = palm_toward(HEAD[0])
        self.step(0, left)
        target = self.item_point("brush:Clay Strips")
        self.step(1, left, pointer_at(target))
        view = self.session.view()
        self.assertEqual(view["panel"]["hover"], "brush:Clay Strips")
        self.assertEqual(view["brushes"], [])
        self.click(2, "brush:Clay Strips", left)
        self.assertEqual(self.scene.brush["name"], "Clay Strips")
        self.assertEqual(self.scene.dabs, [])
        self.assertEqual(self.scene.sculpt_calls, [])
        item = next(i for i in self.session.view()["panel"]["items"] if i.key == "brush:Clay Strips")
        self.assertTrue(item.on)

    def test_trigger_away_from_panel_still_sculpts(self):
        left = palm_toward(HEAD[0])
        self.step(0, left)
        self.step(1, left, pointer_at((0.0, 2.0, 1.0), trigger=1.0))
        self.assertEqual(len(self.scene.dabs), 1)

    def test_radius_slider_follows_the_pointer(self):
        left = palm_toward(HEAD[0])
        self.step(0, left)
        data = self.session.view()["panel"]
        slider = next(i for i in data["items"] if i.key == "radius")
        y = (slider.rect[1] + slider.rect[3]) / 2.0
        self.step(1, left, pointer_at(self.world(data, (slider.rect[0] + 1e-4, y)), trigger=1.0))
        self.assertAlmostEqual(self.session.sculpt.radius, panel.MIN_RADIUS, places=4)
        far = self.world(data, (slider.rect[2] + 0.5, y))
        self.step(2, left, pointer_at(far, trigger=1.0))
        self.assertAlmostEqual(self.session.sculpt.radius, panel.MAX_RADIUS)
        self.step(3, left, pointer_at(far))
        self.step(4, left, pointer_at(self.world(data, (slider.rect[0], y))))
        self.assertAlmostEqual(self.session.sculpt.radius, panel.MAX_RADIUS)
        self.assertEqual(self.scene.dabs, [])

    def test_toggles_strength_and_mode(self):
        left = palm_toward(HEAD[0])
        self.step(0, left)
        self.click(1, "mirror:X", left)
        self.click(3, "direction", left)
        self.assertEqual(self.scene.brush["mirror"], [True, False, False])
        self.assertEqual(self.scene.brush["direction"], "SUBTRACT")
        data = self.session.view()["panel"]
        bar = next(i for i in data["items"] if i.key == "strength")
        point = self.world(data, ((bar.rect[0] * 3 + bar.rect[2]) / 4.0, (bar.rect[1] + bar.rect[3]) / 2.0))
        self.step(5, left, pointer_at(point, trigger=1.0))
        self.step(6, left, pointer_at(point))
        self.assertAlmostEqual(self.scene.brush["strength"], 0.25)
        self.click(7, "mode", left)
        self.assertEqual(self.scene.panel_calls, [("mode", "OBJECT")])
        self.assertIsNone(self.session.undo_log.last())
        labels = [i.label for i in self.session.view()["panel"]["items"]]
        self.assertIn("Sculpt mode", labels)

    def test_badge_in_sculpt_mode_when_panel_is_closed(self):
        self.step(0, palm_away())
        badge = self.session.view()["badge"]
        self.assertTrue(badge["text"].startswith("Draw  |  5.0 cm"))
        self.assertGreater(badge["pose"][0][2], WRIST[2])
        self.scene.sculpt_object = None
        self.step(1, palm_away())
        self.assertIsNone(self.session.view()["badge"])


class PanelLayoutTests(unittest.TestCase):
    def test_object_mode_layout(self):
        items, height = panel.layout({"mode": "OBJECT", "can_sculpt": False, "fps": 72.0})
        mode = next(i for i in items if i.key == "mode")
        self.assertFalse(mode.enabled)
        self.assertEqual(items[-1].label, "72 fps")
        self.assertTrue(all(-height <= i.rect[1] < i.rect[3] <= 0.0 for i in items))

    def test_sculpt_layout_fits_and_rows_do_not_overlap(self):
        state = {"mode": "SCULPT", "brush": "Clay", "radius": 0.05, "strength": None,
                 "direction": None, "mirror": None}
        items, height = panel.layout(state)
        self.assertEqual(sum(1 for i in items if i.key.startswith("brush:")), len(panel.FAVORITES))
        for item in items:
            self.assertTrue(-panel.WIDTH / 2.0 <= item.rect[0] < item.rect[2] <= panel.WIDTH / 2.0)
            self.assertTrue(-height <= item.rect[1])
        for a in items:
            for b in items:
                if a is not b:
                    self.assertFalse(a.rect[0] < b.rect[2] and b.rect[0] < a.rect[2]
                                     and a.rect[1] < b.rect[3] and b.rect[1] < a.rect[3])
        self.assertFalse(next(i for i in items if i.key == "strength").enabled)
        self.assertIsNone(panel.hit(items, (0.0, -0.001)))

    def test_radius_scale_roundtrip(self):
        for radius in (0.005, 0.03, 0.3):
            self.assertAlmostEqual(panel.unit_radius(panel.radius_unit(radius)), radius)
        self.assertEqual(panel.radius_unit(10.0), 1.0)


if __name__ == "__main__":
    unittest.main()
