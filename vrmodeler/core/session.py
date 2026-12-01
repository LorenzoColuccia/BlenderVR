import time
import traceback

from .commands import Commands, register_builtin
from .grab import GrabTool
from .inputs import Buttons, Frame
from .perf import FrameStats

MAX_ERRORS_IN_A_ROW = 20


class Session:
    def __init__(self, scene, recorder=None, haptics=None, clock=time.perf_counter):
        self.scene = scene
        self.recorder = recorder
        self.clock = clock
        self.commands = Commands(scene)
        register_builtin(self.commands)
        self.buttons = Buttons()
        self.grab = GrabTool(scene, self.commands, haptics)
        self.tools = [self.grab]
        self.stats = FrameStats()
        self.last_frame = None
        self.errors = 0
        self.errors_in_a_row = 0
        self.last_error = ""
        self.closed = False
        if recorder is not None:
            self.commands.listeners.append(recorder.command)

    def step(self, frame):
        start = self.clock()
        events = self.buttons.update(frame)
        for tool in self.tools:
            tool.update(frame, events)
        work = self.clock() - start
        self.last_frame = frame
        self.stats.add(frame.t, work)
        self.errors_in_a_row = 0
        if self.recorder is not None:
            self.recorder.frame(frame, work)
        return events

    def fail(self, text):
        self.errors += 1
        self.errors_in_a_row += 1
        self.last_error = text.strip().splitlines()[-1] if text.strip() else "error"
        if self.recorder is not None:
            self.recorder.error(text)
        return self.errors_in_a_row < MAX_ERRORS_IN_A_ROW

    def view(self):
        data = self.grab.view()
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
                    tool.update(self.last_frame, events)
            for tool in self.tools:
                tool.cancel()
        except Exception:
            self.fail(traceback.format_exc())
        finally:
            if self.recorder is not None:
                self.recorder.note("summary", self.stats.summary())
                self.recorder.close()
