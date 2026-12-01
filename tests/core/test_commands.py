import unittest

import fakes
from vrmodeler.core.commands import CommandError, Commands, register_builtin


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.scene = fakes.FakeScene()
        self.scene.add("Cube", (0, 0, 0))
        self.scene.add("Ball", (1, 0, 0))
        self.commands = Commands(self.scene, history=3)
        register_builtin(self.commands)

    def test_set_poses_runs_pushes_undo_and_notifies(self):
        seen = []
        self.commands.listeners.append(seen.append)
        self.commands.run("object.set_poses", items=[["Cube", [1, 2, 3], [1, 0, 0, 0]],
                                                      ["Ball", [4, 5, 6], [1, 0, 0, 0]]])
        self.assertEqual(self.scene.get_pose("Cube")[0], (1, 2, 3))
        self.assertEqual(self.scene.get_pose("Ball")[0], (4, 5, 6))
        self.assertEqual(self.scene.undo_steps, ["VR Move"])
        self.assertEqual(seen[0]["name"], "object.set_poses")

    def test_selection_and_history_commands(self):
        self.commands.run("select.only", name="Ball")
        self.assertEqual(self.scene.selection, ["Ball"])
        self.commands.run("select.none")
        self.assertEqual(self.scene.selection, [])
        self.assertTrue(self.commands.run("edit.undo"))
        self.assertTrue(self.commands.run("edit.redo"))
        self.assertEqual(self.scene.history, ["undo", "redo"])
        self.assertEqual(self.scene.undo_steps, ["VR Select", "VR Deselect"])

    def test_unknown_and_bad_params(self):
        with self.assertRaises(CommandError):
            self.commands.run("object.fly")
        with self.assertRaises(CommandError):
            self.commands.run("select.only")
        with self.assertRaises(CommandError):
            self.commands.run("select.only", name="Cube", speed=2)
        self.assertEqual(self.scene.undo_steps, [])

    def test_duplicate_registration(self):
        with self.assertRaises(CommandError):
            register_builtin(self.commands)

    def test_not_undoable_and_history_limit(self):
        self.commands.register("noop", lambda scene: "ok", undoable=False)
        for _ in range(5):
            self.assertEqual(self.commands.run("noop"), "ok")
        self.assertEqual(len(self.commands.history), 3)
        self.assertEqual(self.scene.undo_steps, [])
        self.assertIn("noop", self.commands.names())
        self.assertIn("object.set_poses", self.commands.names())


if __name__ == "__main__":
    unittest.main()
