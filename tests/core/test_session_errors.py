import os
import tempfile
import unittest

import fakes
from vrmodeler.core import recording
from vrmodeler.core.session import (LOG_EVERY, LOG_REPEATS, MAX_ERRORS_IN_A_ROW,
                                    MAX_KINDS, Session)


class Spy:
    def __init__(self, fail_update=False, fail_cancel=False):
        self.fail_update = fail_update
        self.fail_cancel = fail_cancel
        self.updates = 0
        self.cancels = 0

    def update(self, frame, events):
        self.updates += 1
        if self.fail_update:
            raise ValueError("update failed")
        return events

    def cancel(self):
        self.cancels += 1
        if self.fail_cancel:
            raise ValueError("cancel failed")


class SessionErrorTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "rec.jsonl.gz")

    def tearDown(self):
        self.dir.cleanup()

    def session(self, record=True):
        rec = recording.Recorder(self.path, {"source": "test"}) if record else None
        return Session(fakes.FakeScene(), recorder=rec)

    def test_the_same_error_is_logged_a_few_times_then_rarely(self):
        session = self.session()
        logged = 0
        for _ in range(250):
            session.fail("Traceback\nValueError: same\n")
            logged += session.logged
        session.close()
        self.assertEqual(session.errors, 250)
        self.assertEqual(logged, LOG_REPEATS + 250 // LOG_EVERY)
        self.assertEqual(len(recording.read(self.path).errors), logged)

    def test_each_kind_of_error_gets_its_own_first_copies(self):
        session = self.session(record=False)
        for kind in ("a", "b", "c"):
            for _ in range(LOG_REPEATS + 2):
                session.fail(f"Traceback\nValueError: {kind}\n")
        self.assertEqual(session.kinds, {"ValueError: a": 5, "ValueError: b": 5, "ValueError: c": 5})

    def test_endless_new_messages_stay_bounded(self):
        session = self.session(record=False)
        logged = 0
        for number in range(2000):
            session.fail(f"Traceback\nValueError: object {number}\n")
            logged += session.logged
        self.assertLessEqual(len(session.kinds), MAX_KINDS + 1)
        self.assertLess(logged, 3 * (MAX_KINDS + 1) + 2000 // LOG_EVERY + 1)

    def test_errors_in_a_row_stop_the_session_but_a_good_frame_resets(self):
        session = self.session(record=False)
        for _ in range(MAX_ERRORS_IN_A_ROW - 1):
            self.assertTrue(session.fail("x\nValueError: e\n"))
        session.step(fakes.frame(0.0))
        self.assertTrue(session.fail("x\nValueError: e\n"))
        for _ in range(MAX_ERRORS_IN_A_ROW - 2):
            self.assertTrue(session.fail("x\nValueError: e\n"))
        self.assertFalse(session.fail("x\nValueError: e\n"))

    def test_close_cancels_every_tool_even_if_one_fails(self):
        session = self.session(record=False)
        before, broken, after = Spy(), Spy(fail_update=True, fail_cancel=True), Spy()
        session.tools = [before, broken, after]
        session.last_frame = fakes.frame(0.0)
        session.close(commit=True)
        self.assertEqual([t.cancels for t in (before, broken, after)], [1, 1, 1])
        self.assertEqual([t.updates for t in (before, broken, after)], [1, 1, 1])
        self.assertEqual(session.errors, 2)

    def test_close_without_commit_still_cancels_the_rest(self):
        session = self.session()
        first, broken, last = Spy(), Spy(fail_cancel=True), Spy()
        session.tools = [first, broken, last]
        session.close()
        self.assertEqual([t.cancels for t in (first, broken, last)], [1, 1, 1])
        self.assertEqual(session.errors, 1)
        self.assertEqual(recording.read(self.path).notes[-1]["k"], "summary")

    def test_a_missing_tool_is_reported_and_the_others_still_close(self):
        session = self.session(record=False)
        good = Spy()
        session.tools = [None, good]
        session.close()
        self.assertEqual(good.cancels, 1)
        self.assertEqual(session.errors, 1)
        self.assertIn("NoneType", session.last_error)


if __name__ == "__main__":
    unittest.main()
