import time

import bpy

from ..core import actionspec as spec
from ..core.inputs import HANDS, Frame
from ..core.replay import ReplayFeed
from ..core.simhand import SimState
from . import actionmap
from .navigator import XrNavigator

WAIT_LIMIT = 60.0
ORIGIN = (0.0, 0.0, 0.0)


def read_hand(state, context, index, hand):
    path = spec.USER_PATHS[index]
    hand.grip = (tuple(state.controller_grip_location_get(context, index)),
                 tuple(state.controller_grip_rotation_get(context, index)))
    hand.aim = (tuple(state.controller_aim_location_get(context, index)),
                tuple(state.controller_aim_rotation_get(context, index)))
    values = {}
    for name in spec.float_actions():
        values[name] = state.action_state_get(context, spec.ACTION_SET, name, path)[0]
    hand.trigger = values["trigger"]
    hand.squeeze = values["squeeze"]
    hand.a = values["a"]
    hand.b = values["b"]
    hand.stick_click = values["stick_click"]
    hand.stick = (values["stick_x"], values["stick_y"])
    hand.active = hand.grip[0] != ORIGIN


class XrSource:
    kind = "xr"
    interval = 0.0
    wait_interval = 0.05

    def __init__(self, build_error=""):
        self.created = time.perf_counter()
        self.started = False
        self.finished = False
        self.build_error = build_error
        self.activated = False
        self.navigator = XrNavigator()

    def state(self, context):
        if not bpy.types.XrSessionState.is_running(context):
            return None
        return context.window_manager.xr_session_state

    def read(self, context):
        state = self.state(context)
        now = time.perf_counter()
        if state is None:
            if self.started or now - self.created > WAIT_LIMIT:
                self.finished = True
            return None
        if not self.started:
            self.started = True
            self.activated = actionmap.activate(context)
        frame = Frame(t=now, head=(tuple(state.viewer_pose_location),
                                   tuple(state.viewer_pose_rotation)))
        for index, side in enumerate(HANDS):
            read_hand(state, context, index, frame.hand(side))
        frame.nav = self.navigator.get()
        return frame

    def pulse(self, context, side, amplitude, duration):
        state = self.state(context)
        if state is None:
            return
        path = spec.USER_PATHS[HANDS.index(side)]
        state.haptic_action_apply(context, spec.ACTION_SET, "haptic", path,
                                  duration, 0.0, amplitude)

    def notes(self):
        out = []
        if self.build_error:
            out.append(f"controller actions: {self.build_error}")
        if self.started and not self.activated:
            out.append("controller action set not activated")
        return out


class SimSource:
    kind = "sim"
    interval = 1.0 / 90.0
    wait_interval = 1.0 / 90.0
    navigator = None

    def __init__(self):
        self.sim = SimState()
        self.finished = False

    def read(self, context):
        if self.finished:
            return None
        return self.sim.snapshot(time.perf_counter())

    def pulse(self, context, side, amplitude, duration):
        return None

    def notes(self):
        return []


class ReplaySource:
    kind = "replay"
    interval = 0.0
    wait_interval = 0.002
    navigator = None

    def __init__(self, recording, realtime=True):
        self.feed = ReplayFeed(recording.frames, realtime)

    @property
    def finished(self):
        return self.feed.finished

    def read(self, context):
        return self.feed.next_frame(time.perf_counter())

    def pulse(self, context, side, amplitude, duration):
        return None

    def notes(self):
        return []

    def progress(self):
        return self.feed.progress()
