import math

from . import mathx, placement

HOLD_EXTRA = 15.0
SHOW_DELAY = 0.25
HIDE_DELAY = 0.5
SQUEEZED = 0.5


def angle(head, point):
    ahead = mathx.normalize(mathx.sub(point, head[0]))
    cosine = max(-1.0, min(1.0, mathx.dot(mathx.pose_forward(head), ahead)))
    return math.degrees(math.acos(cosine))


class WristGaze:
    def __init__(self):
        self.open = False
        self.dismissed = False
        self.seen = None
        self.lost = None

    def reset(self):
        self.open = self.dismissed = False
        self.seen = self.lost = None

    def dismiss(self):
        self.reset()
        self.dismissed = True

    def watch(self, frame, hand, values, height, holding):
        pose = placement.mount(hand.grip, values, frame.scale())
        view = angle(frame.head, placement.centre(pose, height))
        front = placement.front(False, placement.facing(pose, height, frame.head[0]))
        return self.update(frame.t, view, values["gaze"], front, hand.squeeze >= SQUEEZED, holding)

    def update(self, t, view, limit, front, blocked, holding):
        if view is None or limit <= 0.0:
            self.reset()
            return False
        hold = limit + HOLD_EXTRA
        if self.dismissed:
            self.dismissed = view <= hold
            return False
        if self.open:
            return self.keep(t, view <= hold or holding)
        if view > limit or not front or blocked:
            self.seen = None
            return False
        self.seen = t if self.seen is None else self.seen
        if t - self.seen >= SHOW_DELAY:
            self.open, self.seen = True, None
        return self.open

    def keep(self, t, looking):
        if looking:
            self.lost = None
            return True
        self.lost = t if self.lost is None else self.lost
        if t - self.lost >= HIDE_DELAY:
            self.open, self.lost = False, None
        return self.open
