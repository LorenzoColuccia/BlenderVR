import unittest

import fakes
from vrmodeler.core.commands import CommandError, Commands, register_builtin


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Cube", (0, 0, 0))
        self.commands = Commands(self.scene, history=3)
        register_builtin(self.commands)

    def test_set_pose_runs_pushes_undo_and_notifies(self):
        seen = []
        self.commands.listeners.append(seen.append)
        self.commands.run("object.set_pose", name="Cube", loc=[1, 2, 3], rot=[1, 0, 0, 0])
        self.assertEqual(self.scene.get_pose("Cube")[0], (1, 2, 3))
        self.assertEqual(self.scene.undo, ["VR Move Object"])
        self.assertEqual(seen[0]["name"], "object.set_pose")

    def test_unknown_and_bad_params(self):
        with self.assertRaises(CommandError):
            self.commands.run("object.fly")
        with self.assertRaises(CommandError):
            self.commands.run("object.set_pose", name="Cube")
        with self.assertRaises(CommandError):
            self.commands.run("object.set_pose", name="Cube", loc=(0, 0, 0),
                              rot=(1, 0, 0, 0), speed=2)
        self.assertEqual(self.scene.undo, [])

    def test_duplicate_registration(self):
        with self.assertRaises(CommandError):
            register_builtin(self.commands)

    def test_not_undoable_and_history_limit(self):
        self.commands.register("noop", lambda scene: "ok", undoable=False)
        for _ in range(5):
            self.assertEqual(self.commands.run("noop"), "ok")
        self.assertEqual(len(self.commands.history), 3)
        self.assertEqual(self.scene.undo, [])
        self.assertEqual(self.commands.names(), ["noop", "object.set_pose"])


if __name__ == "__main__":
    unittest.main()
