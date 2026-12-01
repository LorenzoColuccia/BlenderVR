import os
import tempfile
import unittest

import fakes
from vrmodeler.core import recording
from vrmodeler.core.session import Session


class RecordingTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "rec.jsonl.gz")

    def tearDown(self):
        self.dir.cleanup()

    def record_grab(self):
        scene = fakes.FakeScene()
        scene.add("Cube", (0.0, 0.0, 1.0))
        rec = recording.Recorder(self.path, {"source": "test"})
        session = Session(scene, recorder=rec)
        hands = [
            fakes.hand_at((0.0, 0.0, 0.95)),
            fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0),
            fakes.hand_at((0.5, 0.25, 0.95), squeeze=1.0),
            fakes.hand_at((0.5, 0.25, 0.95)),
        ]
        for i, hand in enumerate(hands):
            session.step(fakes.frame(i * 0.011, right=hand))
        session.fail("Traceback\nValueError: boom\n")
        session.close()
        return scene

    def test_roundtrip(self):
        scene = self.record_grab()
        rec = recording.read(self.path)
        self.assertFalse(rec.truncated)
        self.assertEqual(rec.header["source"], "test")
        self.assertEqual(rec.header["version"], recording.VERSION)
        self.assertEqual(len(rec.frames), 4)
        self.assertEqual(rec.frames[2].right.grip[0], (0.5, 0.25, 0.95))
        self.assertTrue(rec.frames[1].right.active)
        self.assertEqual([c["name"] for c in rec.commands], ["select.only", "object.set_poses"])
        self.assertEqual(len(rec.errors), 1)
        self.assertEqual(rec.notes[-1]["k"], "summary")
        self.assertEqual(scene.get_pose("Cube")[0], (0.5, 0.25, 1.0))

    def test_truncated_file_keeps_complete_lines(self):
        self.record_grab()
        with open(self.path, "rb") as f:
            data = f.read()
        with open(self.path, "wb") as f:
            f.write(data[: len(data) - 12])
        rec = recording.read(self.path)
        self.assertTrue(rec.truncated)
        self.assertEqual(rec.header["source"], "test")

    def test_nav_roundtrip(self):
        f = fakes.frame(0.5)
        self.assertNotIn("n", recording.frame_to_dict(f))
        f.nav = ((1.0, 2.0, 3.0), (1.0, 0.0, 0.0, 0.0), 0.25)
        self.assertEqual(recording.frame_from_dict(recording.frame_to_dict(f)).nav, f.nav)

    def test_frame_dict_roundtrip(self):
        f = fakes.frame(1.5, right=fakes.hand_at((1, 2, 3), squeeze=0.5))
        f.right.stick = (0.25, -1.0)
        back = recording.frame_from_dict(recording.frame_to_dict(f))
        self.assertEqual(back.right.stick, (0.25, -1.0))
        self.assertEqual(back.right.squeeze, 0.5)
        self.assertFalse(back.left.active)


if __name__ == "__main__":
    unittest.main()
