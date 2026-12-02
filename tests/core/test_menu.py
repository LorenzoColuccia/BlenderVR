import unittest

import fakes
from vrmodeler.core import mathx, panel
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry

WRIST = (0.0, 0.0, 1.2)
HEAD = ((0.0, -0.5, 1.5), mathx.q_look(mathx.normalize(mathx.sub(WRIST, (0.0, -0.5, 1.5)))))
PALM = (1.0, 0.0, 0.0)


def palm_toward(target, amount=1.0):
    to_target = mathx.normalize(mathx.sub(target, WRIST))
    away = mathx.normalize(mathx.cross(to_target, (1.0, 0.0, 0.0)))
    direction = mathx.normalize(mathx.add(mathx.mul(to_target, amount),
                                          mathx.mul(away, (1.0 - amount * amount) ** 0.5)))
    return fakes.hand_at(WRIST, rot=mathx.q_between(PALM, direction))


def palm_away():
    return fakes.hand_at(WRIST, rot=mathx.q_between(PALM, (0.0, 1.0, 0.0)))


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
        fakes.open_menu(self)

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
        self.session.menu.pinned = False
        hand = palm_away()
        self.step(0, hand)
        self.assertIsNone(self.session.view()["panel"])
        hand.b = 1.0
        self.step(1, hand)
        self.assertIsNotNone(self.session.view()["panel"])
        self.assertEqual(self.session.shortcuts.seen, 0)
        hand.b = 0.0
        self.step(2, hand)
        hand.b = 1.0
        self.step(3, hand)
        self.assertIsNone(self.session.view()["panel"])

    def test_pointing_at_the_left_hand_opens_the_panel_and_then_the_panel_is_what_you_point_at(self):
        self.session.menu.pinned = False
        left = palm_toward(HEAD[0])
        self.step(0, left, pointer_at((0.5, 0.5, 1.2)))
        self.assertIsNone(self.session.view()["ball"])
        self.step(1, left, pointer_at(WRIST))
        self.assertEqual(self.session.view()["ball"][0], WRIST)
        self.step(2, left, pointer_at(WRIST, trigger=1.0))
        data = self.session.view()["panel"]
        self.assertIsNotNone(data)
        self.assertFalse(data["back"])
        normal = mathx.q_rotate(data["pose"][1], (0.0, 0.0, 1.0))
        self.assertGreater(mathx.dot(normal, mathx.normalize(mathx.sub(HEAD[0], WRIST))), 0.999)
        self.step(3, left, pointer_at(WRIST))
        self.assertIsNone(self.session.view()["ball"])
        self.assertIsNotNone(self.session.view()["panel"]["pointer"])
        self.step(4, left, pointer_at(WRIST, trigger=1.0))
        self.step(5, left, pointer_at(WRIST))
        self.assertTrue(self.session.menu.pinned)
        self.assertEqual(self.scene.dabs, [])
        self.click(8, "close", left)
        self.assertIsNone(self.session.view()["panel"])
        self.assertFalse(self.session.menu.pinned)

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
        start = (-0.4, -0.4, 1.3)
        aim = mathx.normalize(mathx.sub((0.0, 2.0, 1.0), start))
        self.step(1, left, fakes.hand_at(start, rot=mathx.q_look(aim), trigger=1.0))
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
        self.click(7, "mode:OBJECT", left)
        self.assertEqual(self.scene.panel_calls, [("mode", "OBJECT")])
        self.assertEqual(self.session.undo_log.last(), Entry("mode", 1))
        items = {i.key: i for i in self.session.view()["panel"]["items"]}
        self.assertTrue(items["mode:OBJECT"].on)
        self.assertIn("add:cube", items)
        self.assertNotIn("ptab:Object", items)

    def test_badge_in_sculpt_mode_when_panel_is_closed(self):
        self.session.menu.pinned = False
        self.step(0, palm_away())
        self.assertIsNone(self.session.view()["badge"])
        self.session.menu.show_status = True
        self.step(1, palm_away())
        badge = self.session.view()["badge"]
        self.assertTrue(badge["text"].endswith("Blob  |  Draw 5.0 cm"))
        self.assertGreater(badge["pose"][0][2], WRIST[2])
        self.scene.sculpt_object = None
        self.step(1, palm_away())
        self.assertIsNone(self.session.view()["badge"])


if __name__ == "__main__":
    unittest.main()
