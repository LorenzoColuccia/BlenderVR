import unittest

import fakes
from test_clay_tool import ClayBase, pen
from test_interface import UiSession

from vrmodeler.core import shortcuts, volume_prefs
from vrmodeler.core.session import Session
from vrmodeler.core.toolstate import ToolState
from vrmodeler.core.undolog import Entry


class SolidToolTests(ClayBase):
    def setUp(self):
        super().setUp()
        self.scene.solids = True
        self.tools.object_volume = True

    def stroke(self, x0=0.0, x1=0.5):
        self.step(0, pen(x0))
        self.step(1, pen(x0, trigger=0.9))
        self.step(2, pen(x1, trigger=0.9))
        self.step(3, pen(x1))

    def test_the_cell_size_is_passed_only_when_the_option_and_keep_uniform_are_on(self):
        self.stroke()
        self.assertEqual(self.scene.cells, [volume_prefs.DEFAULT])
        self.tools.uniform = False
        self.stroke()
        self.assertEqual(self.scene.cells[-1], None)
        self.tools.uniform = True
        self.tools.object_volume = False
        self.stroke()
        self.assertEqual(self.scene.cells[-1], None)

    def test_the_stroke_lands_through_the_volume_with_no_boolean_and_no_remesh(self):
        self.stroke()
        volume = self.scene.volumes[0]
        self.assertEqual((volume.released, volume.settled, volume.finished), (1, 1, 1))
        self.assertEqual((self.scene.stamps, self.scene.remeshes), (0, 0))
        self.assertEqual((self.scene.commits, self.session.undo_log.last()), (1, Entry("shape", 1)))

    def test_the_release_gives_the_cutter_back_before_the_object_is_written(self):
        order = []
        self.tools.sign = "subtract"
        self.scene.carving = True
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.step(2, pen(0.5, trigger=0.9))
        volume = self.scene.volumes[0]
        volume.release = lambda: order.append("release")
        volume.finish = lambda: (order.append("finish"), (True, None))[1]
        self.step(3, pen(0.5))
        self.assertEqual(order, ["release", "finish"])

    def test_a_volume_that_changed_nothing_counts_as_a_refused_stroke(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.scene.volumes[0].result = (False, "No change")
        self.step(2, pen(0.0))
        self.assertEqual((self.scene.commits, self.session.shape.failed, self.tools.note),
                         (0, 1, "No change"))
        self.assertEqual(self.scene.remeshes, 0)

    def test_losing_the_hand_also_writes_the_object_once(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.session.shape.cancel()
        self.session.shape.cancel()
        self.assertEqual(self.scene.volumes[0].finished, 1)

    def test_a_rollover_writes_the_object_and_goes_on_with_a_new_volume(self):
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.scene.volumes[0].limit = 2
        self.step(2, pen(0.2, trigger=0.9))
        self.step(3, pen(0.4, trigger=0.9))
        self.assertEqual(self.scene.volumes[0].finished, 1)
        self.assertEqual(len(self.scene.volumes), 2)
        self.assertEqual(self.scene.cells, [volume_prefs.DEFAULT] * 2)

    def test_a_refusal_note_is_shown_while_the_old_path_runs_and_stays_after_the_release(self):
        self.scene.solids = False
        real = self.scene.clay_volume

        def refusing(*args, **kwargs):
            self.scene.volume_note = "Object volume off: Mesh is not closed"
            return real(*args, **kwargs)

        self.scene.clay_volume = refusing
        self.step(0, pen(0.0))
        self.step(1, pen(0.0, trigger=0.9))
        self.assertEqual(self.tools.note, "Object volume off: Mesh is not closed")
        self.step(2, pen(0.0))
        self.assertEqual(self.tools.note, "Object volume off: Mesh is not closed")
        self.assertEqual(self.scene.stamps, 1)


class VolumeNumbersTests(unittest.TestCase):
    def test_bad_values_fall_back_and_good_ones_are_clamped(self):
        for bad in (None, "x", True, float("nan"), float("inf"), [1]):
            self.assertEqual(volume_prefs.clean_cell(bad), 0.006)
        self.assertEqual(volume_prefs.clean_cell(9), 0.03)
        self.assertEqual(volume_prefs.clean_cell(0.0), 0.002)

    def test_the_stored_dictionary_is_cleaned_and_off_by_default(self):
        self.assertEqual(volume_prefs.clean(None), {"on": False, "cell": 0.006})
        self.assertEqual(volume_prefs.clean({"on": "yes", "cell": "x"})["on"], False)
        self.assertEqual(volume_prefs.clean({"on": True, "cell": 0.01}), {"on": True, "cell": 0.01})

    def test_a_nudge_moves_by_one_millimetre_and_stops_at_the_ends(self):
        value = volume_prefs.clean(None)
        self.assertAlmostEqual(volume_prefs.nudged(value, 1)["cell"], 0.007)
        self.assertAlmostEqual(volume_prefs.nudged(value, -1)["cell"], 0.005)
        for _ in range(60):
            value = volume_prefs.nudged(value, 1)
        self.assertEqual(value["cell"], 0.03)
        for _ in range(60):
            value = volume_prefs.nudged(value, -1)
        self.assertEqual(value["cell"], 0.002)
        self.assertEqual(volume_prefs.text(0.006), "6 mm")

    def test_the_tool_state_and_the_preferences_keep_the_choice(self):
        tools = ToolState(0.3, {"on": True, "cell": 0.01})
        self.assertEqual((tools.object_volume, tools.volume_cell), (True, 0.01))
        self.assertEqual((ToolState().object_volume, ToolState().volume_cell), (False, volume_prefs.DEFAULT))
        saved = []
        prefs = shortcuts.Preferences({"volume": {"on": True, "cell": 0.004}}, saved.append)
        prefs.save()
        self.assertEqual(saved[-1]["volume"], {"on": True, "cell": 0.004})
        self.assertEqual(shortcuts.Preferences({"volume": 5}).volume["on"], False)

    def test_a_session_starts_with_the_stored_choice(self):
        scene = fakes.FakeScene()
        scene.load_preferences = lambda: {"volume": {"on": True, "cell": 0.009}}
        tools = Session(scene).tool_state
        self.assertEqual((tools.object_volume, tools.volume_cell), (True, 0.009))


class VolumeCardTests(UiSession):
    def settings(self):
        self.step()
        self.click("ptab:Settings")
        self.step()

    def test_the_card_shows_the_switch_and_the_cell_size(self):
        self.settings()
        items = self.items()
        self.assertEqual((items["ov"].on, items["vc-value"].label), (False, "6 mm"))
        for key in ("vc:-1", "vc:1", "vc-label", "vc-hint"):
            self.assertIn(key, items)

    def test_the_switch_changes_the_tools_and_the_saved_preference(self):
        self.settings()
        self.click("ov")
        self.assertTrue(self.session.tool_state.object_volume)
        self.assertTrue(self.scene.preferences["volume"]["on"])
        self.assertTrue(self.items()["ov"].on)
        self.click("ov")
        self.assertFalse(self.session.tool_state.object_volume)
        self.assertEqual(self.scene.undo_steps, [])

    def test_the_nudges_change_the_cell_size_and_the_label(self):
        self.settings()
        self.click("vc:1")
        self.click("vc:1")
        self.assertAlmostEqual(self.session.tool_state.volume_cell, 0.008)
        self.assertAlmostEqual(self.scene.preferences["volume"]["cell"], 0.008)
        self.assertEqual(self.items()["vc-value"].label, "8 mm")
        self.click("vc:-1")
        self.assertEqual(self.items()["vc-value"].label, "7 mm")


if __name__ == "__main__":
    unittest.main()
