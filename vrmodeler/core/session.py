import time
import traceback

from . import pivot, shortcuts, start_view
from .blade import BladeTool
from .calibrate import Calibration
from .commands import Commands, register_builtin
from .deform_tool import DeformTool
from .edit import EditTool
from .gizmo_tool import GizmoTool
from .grab import GrabTool
from .hint_tool import HintTool
from .inputs import POINTERS, Buttons, Frame
from .knife_tool import KnifeTool
from .menu import MENU_HAND, POINTER_HAND, MenuTool
from .metro_tool import MetroTool
from .navtool import NavigationTool
from .perf import FrameStats
from .place_tool import PlaceTool
from .quickmode import QuickMode
from .sculpt import SculptTool
from .shape_tool import ShapeTool
from .toolstate import ToolState
from .undolog import UndoLog
from .xform_tool import XformTool

MAX_ERRORS_IN_A_ROW = 20
MAX_SELECTED_BOXES = 32
LOG_REPEATS = 3
LOG_EVERY = 100
MAX_KINDS = 40
DEFAULT_SETTINGS = {"grab_boost": 1.2, "scale_world": False}


class Session:
    def __init__(self, scene, recorder=None, haptics=None, navigator=None,
                 settings=None, clock=time.perf_counter):
        self.scene = scene
        self.recorder = recorder
        self.clock = clock
        self.commands = Commands(scene)
        register_builtin(self.commands)
        self.undo_log = UndoLog(capacity=scene.undo_capacity)
        self.commands.undo_listeners.append(lambda label: self.undo_log.push("step", 1))
        self.buttons = Buttons()
        self.calibration = Calibration()
        self.prefs = shortcuts.Preferences(scene.load_preferences(), scene.save_preferences)
        self.grab = GrabTool(scene, self.commands, haptics, log=self.undo_log)
        self.settings = {**DEFAULT_SETTINGS, **(settings or {})}
        self.navigation = NavigationTool(navigator, haptics,
                                         boost=self.settings["grab_boost"],
                                         scale_world=self.settings["scale_world"],
                                         center=lambda: pivot.view_pivot(scene),
                                         start=None if navigator is None else start_view.StartView(
                                             navigator, lambda: self.prefs.start))
        note = recorder.note if recorder is not None else None
        self.tool_state = ToolState(self.prefs.brush_distance, self.prefs.volume)
        self.sculpt = SculptTool(scene, self.undo_log, note=note, tools=self.tool_state,
                                 busy=lambda side: self.menu.covers(side),
                                 stabilize=self.prefs.stabilizer)
        self.quick = QuickMode(scene, self.sculpt)
        self.sculpt.stroke_mode = self.quick.stroke_mode
        self.shape = ShapeTool(scene, self.undo_log, self.sculpt, self.tool_state, haptics, note)
        self.place = PlaceTool(scene, self.undo_log, self.sculpt, self.tool_state, haptics, note)
        self.xform = XformTool(scene, self.commands, self.tool_state, haptics, note)
        self.gizmo = GizmoTool(scene, self.commands, self.tool_state, haptics, note,
                               busy=lambda: self.menu.covers(POINTER_HAND))
        self.knife = KnifeTool(scene, self.undo_log, self.tool_state, haptics, note)
        self.deform = DeformTool(scene, self.undo_log, self.sculpt, self.tool_state, haptics, note)
        self.metro = MetroTool(scene, self.tool_state, haptics, note)
        self.blade = BladeTool(scene, self.undo_log, self.tool_state, haptics, note)
        self.edit = EditTool(scene, self.undo_log, self.tool_state, haptics)
        self.stats = FrameStats()
        self.menu = MenuTool(scene, self.sculpt, self.undo_log, haptics, fps=self.stats.fps,
                             tools=self.tool_state, note=note)
        self.shortcuts = shortcuts.ShortcutTool(
            self.prefs, lambda action, hand: shortcuts.execute(self, action, hand), self.grab.drop,
            self.quick.hold)
        self.menu.shortcuts = self.shortcuts
        self.quick.on_panel = self.menu.hold
        self.menu.show_status = self.prefs.status
        self.hints = HintTool(self.prefs, self.tool_state, scene, self.menu)
        self.tools = [self.shortcuts, self.quick, self.menu, self.gizmo, self.blade, self.sculpt,
                      self.shape, self.knife, self.deform, self.metro, self.edit, self.place,
                      self.xform, self.grab, self.hints, self.navigation]
        self.last_frame = None
        self.errors = 0
        self.errors_in_a_row = 0
        self.last_error = ""
        self.kinds = {}
        self.logged = False
        self.closed = False
        if recorder is not None:
            self.commands.listeners.append(recorder.command)

    def step(self, frame):
        start = self.clock()
        self.tool_state.sync(self.scene.current_mode())
        raw = frame
        frame = self.calibration.apply(raw, self.buttons.is_down)
        events = [e for e in self.buttons.update(frame)
                  if e.button != "trigger" or e.hand in POINTERS]
        for tool in self.tools:
            events = tool.update(frame, events)
        work = self.clock() - start
        self.last_frame = frame
        self.stats.add(frame.t, work)
        self.errors_in_a_row = 0
        if self.recorder is not None:
            self.recorder.frame(raw, work)
        return events

    def history(self, kind):
        if self.grab.interrupt() or self.edit.interrupt() or self.xform.interrupt() or self.gizmo.interrupt():
            return ("none", None)
        return self.undo_log.plan(kind)

    def fail(self, text):
        self.errors += 1
        self.errors_in_a_row += 1
        self.last_error = text.strip().splitlines()[-1] if text.strip() else "error"
        kind = self.last_error if (self.last_error in self.kinds
                                   or len(self.kinds) < MAX_KINDS) else "other"
        seen = self.kinds[kind] = self.kinds.get(kind, 0) + 1
        self.logged = seen <= LOG_REPEATS or seen % LOG_EVERY == 0
        if self.recorder is not None and self.logged:
            self.recorder.error(text)
        return self.errors_in_a_row < MAX_ERRORS_IN_A_ROW

    def guard(self, tool, method, *args):
        try:
            return getattr(tool, method)(*args)
        except Exception:
            self.fail(traceback.format_exc())
            return None

    def boxes(self, grab):
        states = {}
        for name in self.scene.selected()[:MAX_SELECTED_BOXES]:
            states[name] = "selected"
        for store in (grab["ray"], grab["near"]):
            for name in store.values():
                states[name] = "hover"
        for names in grab["held"].values():
            for name in names:
                states[name] = "held"
        return [(state, self.scene.box(name)) for name, state in states.items()]

    def mirror_view(self, data):
        fixed, halo = self.prefs.mirror_axes, self.prefs.mirror_halo
        frame = self.scene.mirror_frame() if fixed or halo or data["brushes"] else None
        shown = bool(frame) and (fixed or (halo and any(frame["on"])))
        data["mirror_planes"] = [dict(frame, fixed=fixed, halo=halo)] if shown else []
        data["mirror"] = frame if frame and any(frame["on"]) else None

    def view(self):
        data = self.grab.view()
        for tool in (self.navigation, self.sculpt, self.blade, self.shape, self.place, self.xform,
                     self.gizmo, self.knife, self.deform, self.metro, self.edit, self.hints):
            data.update(tool.view())
        data["sculpt_target"] = self.scene.sculpt_target()
        data["edit_target"] = self.scene.edit_target()
        data.update(self.menu.view())
        if data["panel"] is not None:
            hidden = {side for side in (MENU_HAND, POINTER_HAND) if self.menu.covers(side)}
            for key in ("brushes", "blades", "shapes", "places", "knives", "spheres", "balls", "edit_hover"):
                data[key] = [b for b in data[key] if b["side"] not in hidden]
        self.mirror_view(data)
        if self.gizmo.owns_pointer():
            data["ray"] = {}
        data["boxes"] = self.boxes(data)
        data["outline"] = self.prefs.outline
        data["lens"] = self.prefs.lens
        data["stats"] = self.stats.summary()
        data["errors"] = self.errors
        data["last_error"] = self.last_error
        data["frame"] = self.last_frame or Frame()
        return data

    def close(self, commit=False):
        if self.closed:
            return
        self.closed = True
        try:
            if commit and self.last_frame is not None:
                events = self.buttons.release_all()
                for tool in self.tools:
                    left = self.guard(tool, "update", self.last_frame, events)
                    events = events if left is None else left
            for tool in self.tools:
                self.guard(tool, "cancel")
        except Exception:
            self.fail(traceback.format_exc())
        finally:
            if self.recorder is not None:
                self.recorder.note("summary", self.stats.summary())
                self.recorder.close()
