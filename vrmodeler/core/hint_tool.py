from . import gaze, hand_hints, mathx
from .menu import POINTER_HAND

ANGLE = 30.0
AWAY = 0.35


class HintTool:
    def __init__(self, prefs, tools, scene, menu):
        self.prefs = prefs
        self.tools = tools
        self.scene = scene
        self.menu = menu
        self.gaze = gaze.WristGaze()
        self.item = None

    def update(self, frame, events):
        hand = frame.hand(POINTER_HAND)
        self.item = None
        if not self.prefs.hints or not hand.active:
            self.gaze.reset()
            return events
        head = frame.head
        view = gaze.angle(head, hand.grip[0])
        toward = mathx.dot(mathx.pose_forward(hand.aim), mathx.normalize(mathx.sub(head[0], hand.aim[0])))
        if self.gaze.update(frame.t, view, ANGLE, toward > -AWAY, False, False):
            rows = hand_hints.lines(self.prefs.shortcuts, self.scene.current_mode(), self.tools, self.menu.pinned)
            self.item = {"pose": hand_hints.pose(hand.grip[0], head, frame.scale()), "lines": rows}
        return events

    def cancel(self):
        self.gaze.reset()
        self.item = None

    def view(self):
        return {"hints": [] if self.item is None else [self.item]}
