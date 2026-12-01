import os
import tempfile
import unittest

import fakes
from vrmodeler.core import recording, replay
from vrmodeler.core.session import Session


class ReplayTests(unittest.TestCase):
    def test_replay_reproduces_final_pose(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "r.jsonl.gz")
            live = fakes.FakeScene()
            live.add("Cube", (0.0, 0.0, 1.0))
            session = Session(live, recorder=recording.Recorder(path, {}))
            moves = [(0.0, 0.0), (0.0, 1.0), (0.3, 1.0), (0.6, 1.0), (0.6, 0.0)]
            for i, (x, squeeze) in enumerate(moves):
                session.step(fakes.frame(i / 90, right=fakes.hand_at((x, 0.0, 0.95), squeeze=squeeze)))
            session.close()
            again = fakes.FakeScene()
            again.add("Cube", (0.0, 0.0, 1.0))
            rec = recording.read(path)
            result = replay.summary(replay.run(rec, again))
        self.assertEqual(again.get_pose("Cube"), live.get_pose("Cube"))
        self.assertEqual(result["frames"], 5)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(len(result["commands"]), 2)
        recorded = replay.recorded_stats(rec)
        self.assertEqual(recorded["frames"], 5)
        self.assertAlmostEqual(recorded["fps"], 90.0, places=2)

    def test_replay_counts_errors(self):
        scene = fakes.FakeScene()
        scene.add("Cube", (0.0, 0.0, 1.0))
        scene.select_only = None
        rec = recording.Recording(frames=[
            fakes.frame(0, right=fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0)),
            fakes.frame(1, right=fakes.hand_at((0.0, 0.0, 0.95), squeeze=1.0)),
        ])
        result = replay.summary(replay.run(rec, scene))
        self.assertEqual(result["errors"], 1)
        self.assertIn("NoneType", result["last_error"])

    def test_feed_realtime_pacing(self):
        frames = [fakes.frame(10.0 + i * 0.5) for i in range(3)]
        feed = replay.ReplayFeed(frames, realtime=True)
        self.assertIs(feed.next_frame(100.0), frames[0])
        self.assertIsNone(feed.next_frame(100.2))
        self.assertIs(feed.next_frame(100.5), frames[1])
        self.assertIs(feed.next_frame(102.0), frames[2])
        self.assertTrue(feed.finished)
        self.assertIsNone(feed.next_frame(103.0))
        self.assertEqual(feed.progress(), 1.0)

    def test_feed_fast(self):
        frames = [fakes.frame(i) for i in range(3)]
        feed = replay.ReplayFeed(frames, realtime=False)
        self.assertEqual([feed.next_frame(0.0) for _ in range(3)], frames)


if __name__ == "__main__":
    unittest.main()
