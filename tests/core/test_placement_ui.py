import os
import tempfile
import unittest

import fakes
from test_menu import HEAD, palm_away, palm_toward, pointer_at

from vrmodeler.core import mathx, placement, recording
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session


class SettingsEditor(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.selection = ["Blob"]
        self.session = Session(self.scene)
        fakes.open_menu(self)
        self.left = palm_toward(HEAD[0])
        self.t = 0

    def step(self, right=None):
        self.t += 1
        frame = Frame(t=self.t, head=HEAD, left=self.left, right=right or fakes.Hand())
        return self.session.step(frame)

    def items(self):
        return {i.key: i for i in self.session.view()["panel"]["items"]}

    def click(self, key):
        data = self.session.view()["panel"]
        item = self.items()[key]
        local = ((item.rect[0] + item.rect[2]) / 2.0, (item.rect[1] + item.rect[3]) / 2.0)
        origin, rot, scale = data["pose"]
        target = mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))
        self.step(pointer_at(target, trigger=1.0))
        self.step(pointer_at(target))

    def test_steppers_change_saves_and_move_the_panel(self):
        self.step()
        self.click("ptab:Settings")
        self.assertIn("plcopen", self.items())
        self.assertNotIn("plc:depth:1", self.items())
        self.click("plcopen")
        items = self.items()
        for name in placement.NAMES:
            self.assertIn(f"plc:{name}:1", items)
            self.assertIn(f"plc:{name}:-1", items)
        self.assertEqual(items["val:depth"].label, "+10 cm")
        before = self.session.view()["panel"]["pose"][0]
        self.click("plc:depth:1")
        self.assertAlmostEqual(self.session.prefs.placement["depth"], 0.12)
        self.assertAlmostEqual(self.scene.preferences["placement"]["depth"], 0.12)
        self.step()
        self.assertEqual(self.items()["val:depth"].label, "+12 cm")
        after = self.session.view()["panel"]["pose"][0]
        self.assertAlmostEqual(mathx.distance(before, after), 0.02, places=6)
        self.assertEqual(items["val:gaze"].label, "off")
        for _ in range(6):
            self.click("plc:gaze:1")
        self.assertEqual(self.session.prefs.placement["gaze"], 30.0)
        self.assertEqual(self.scene.preferences["placement"]["gaze"], 30.0)
        self.step()
        self.assertEqual(self.items()["val:gaze"].label, "30 deg")
        self.click("plcreset")
        self.assertEqual(self.session.prefs.placement["gaze"], 0.0)
        self.click("plc:tilt:-1")
        self.assertEqual(self.session.prefs.placement["tilt"], -5.0)
        self.step()
        self.assertEqual(self.items()["val:turn"].label, "0 deg")
        self.click("plc:turn:1")
        self.click("plc:turn:1")
        self.assertEqual(self.session.prefs.placement["turn"], 10.0)
        self.assertEqual(self.scene.preferences["placement"]["turn"], 10.0)
        self.step()
        self.assertEqual(self.items()["val:turn"].label, "+10 deg")
        self.click("plcreset")
        self.assertEqual(self.session.prefs.placement, placement.DEFAULTS)
        self.click("plcopen")
        self.assertIn("scset:*", self.items())


class BackOfThePanel(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.sculpt_object = "Blob"
        self.scene.hit_distance = 1.0
        self.scene.touch_anywhere = True
        self.session = Session(self.scene)
        fakes.open_menu(self)

    def step(self, t, left, right=None):
        frame = Frame(t=t, head=HEAD, left=left, right=right or fakes.Hand())
        return self.session.step(frame)

    def test_front_follows_which_side_faces_the_eyes(self):
        self.step(0, palm_toward(HEAD[0]))
        self.assertFalse(self.session.view()["panel"]["back"])
        self.step(1, palm_away())
        self.assertTrue(self.session.view()["panel"]["back"])
        self.step(2, palm_toward(HEAD[0]))
        self.assertFalse(self.session.view()["panel"]["back"])

    def test_seen_from_behind_the_panel_is_inert_and_sculpting_goes_on(self):
        left = palm_away()
        self.step(0, left)
        data = self.session.view()["panel"]
        close = next(i for i in data["items"] if i.key == "close")
        origin, rot, scale = data["pose"]
        local = ((close.rect[0] + close.rect[2]) / 2.0, (close.rect[1] + close.rect[3]) / 2.0)
        target = mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))
        self.step(1, left, pointer_at(target))
        self.assertIsNone(self.session.view()["panel"]["hover"])
        self.assertIsNone(self.session.view()["panel"]["pointer"])
        self.step(2, left, pointer_at(target, trigger=1.0))
        self.assertTrue(self.session.menu.pinned)
        self.assertEqual(len(self.scene.dabs), 1)


class HoverStability(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Blob", (0.0, 2.0, 1.0), radius=0.5)
        self.scene.sculpt_object = "Blob"
        self.pulses = []
        self.session = Session(self.scene, haptics=lambda *args: self.pulses.append(args))
        fakes.open_menu(self)
        self.left = palm_toward(HEAD[0])
        self.t = 0
        self.step()
        self.data = self.session.view()["panel"]
        self.item = next(i for i in self.data["items"] if i.key == "brush:Clay Strips")

    def step(self, right=None):
        self.t += 1
        return self.session.step(Frame(t=self.t, head=HEAD, left=self.left,
                                       right=right or fakes.Hand()))

    def aim_at(self, dx):
        origin, rot, scale = self.data["pose"]
        y = (self.item.rect[1] + self.item.rect[3]) / 2.0
        local = (self.item.rect[2] + dx, y)
        point = mathx.add(origin, mathx.q_rotate(rot, mathx.mul((local[0], local[1], 0.0), scale)))
        self.step(pointer_at(point))
        return self.session.view()["panel"]["hover"]

    def test_hover_holds_a_few_millimetres_outside_the_item(self):
        self.assertEqual(self.aim_at(-0.004), self.item.key)
        self.assertEqual(self.aim_at(0.002), self.item.key)
        self.assertNotEqual(self.aim_at(0.0045), self.item.key)
        self.assertNotEqual(self.aim_at(0.002), self.item.key)

    def test_trembling_on_the_edge_gives_a_single_pulse(self):
        for index in range(12):
            self.aim_at(-0.0005 if index % 2 else 0.0005)
        self.assertEqual(len(self.pulses), 1)
        self.assertEqual(self.session.view()["panel"]["hover"], self.item.key)


class PlacementInRecordings(unittest.TestCase):
    def test_every_new_placement_is_noted_once(self):
        scene = fakes.FakeScene()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "rec.jsonl.gz")
            session = Session(scene, recorder=recording.Recorder(path, {}))
            self.session = session
            fakes.open_menu(self)
            left = palm_toward(HEAD[0])
            for t in range(3):
                session.step(Frame(t=t, head=HEAD, left=left, right=fakes.Hand()))
            session.prefs.nudge("depth", 1)
            for t in range(3, 6):
                session.step(Frame(t=t, head=HEAD, left=left, right=fakes.Hand()))
            session.close()
            notes = [n for n in recording.read(path).notes if n["k"] == "placement"]
        self.assertEqual([round(n["depth"], 2) for n in notes], [0.10, 0.12])
        self.assertEqual(sorted(k for k in notes[0] if k not in ("k", "t")),
                         sorted(placement.NAMES))


if __name__ == "__main__":
    unittest.main()
