import math

from . import mathx
from .inputs import HANDS

IDENTITY = (mathx.ORIGIN, mathx.IDENTITY_Q, 1.0)
TURN_ANGLE = math.radians(30.0)
STICK_PRESS = 0.7
STICK_RELEASE = 0.3
MIN_SPAN = 1e-3


def sim_apply(sim, point):
    loc, rot, scale = sim
    return mathx.add(loc, mathx.q_rotate(rot, mathx.mul(point, scale)))


def sim_compose(a, b):
    la, ra, sa = a
    lb, rb, sb = b
    loc = mathx.add(la, mathx.q_rotate(ra, mathx.mul(lb, sa)))
    return (loc, mathx.q_normalize(mathx.q_mul(ra, rb)), sa * sb)


def sim_inverse(sim):
    loc, rot, scale = sim
    inv_rot = mathx.q_conj(rot)
    return (mathx.mul(mathx.q_rotate(inv_rot, loc), -1.0 / scale), inv_rot, 1.0 / scale)


def yaw(angle):
    return mathx.q_from_axis_angle((0.0, 0.0, 1.0), angle)


def heading(v):
    return math.atan2(v[1], v[0])


def one_hand(anchor, current):
    return (mathx.sub(anchor, current), mathx.IDENTITY_Q, 1.0)


def two_hands(a0, b0, a, b, min_ratio=0.0, max_ratio=math.inf):
    span = mathx.distance(a, b)
    ratio = mathx.distance(a0, b0) / span if span > MIN_SPAN else 1.0
    ratio = min(max(ratio, min_ratio), max_ratio)
    flat0 = (b0[0] - a0[0], b0[1] - a0[1])
    flat = (b[0] - a[0], b[1] - a[1])
    angle = 0.0
    if math.hypot(*flat0) > MIN_SPAN and math.hypot(*flat) > MIN_SPAN:
        angle = heading(flat0) - heading(flat)
    rot = yaw(angle)
    mid0 = mathx.lerp(a0, b0, 0.5)
    mid = mathx.lerp(a, b, 0.5)
    return (mathx.sub(mid0, mathx.q_rotate(rot, mathx.mul(mid, ratio))), rot, ratio)


def turn_around(point, angle):
    rot = yaw(angle)
    return (mathx.sub(point, mathx.q_rotate(rot, point)), rot, 1.0)


class NavigationTool:
    def __init__(self, navigator, haptics=None):
        self.navigator = navigator
        self.haptics = haptics
        self.anchors = {}
        self.armed = {side: True for side in HANDS}
        self.home = None
        self.turns = 0

    def available(self):
        return self.navigator is not None and self.navigator.get() is not None

    def reanchor(self, frame):
        for side in list(self.anchors):
            self.anchors[side] = frame.hand(side).grip[0]

    def handle(self, frame, events):
        rest = []
        for event in events:
            if event.button == "squeeze":
                if event.pressed:
                    self.anchors[event.hand] = frame.hand(event.hand).grip[0]
                    self.pulse(event.hand, 0.15)
                else:
                    self.anchors.pop(event.hand, None)
                self.reanchor(frame)
            elif event.button == "stick_click" and event.pressed:
                self.navigator.set(self.home)
                self.anchors.clear()
                self.pulse(event.hand, 0.5)
            else:
                rest.append(event)
        return rest

    def grab_delta(self, frame, current):
        held = [side for side in HANDS if side in self.anchors]
        if len(held) == 1:
            side = held[0]
            return one_hand(self.anchors[side], frame.hand(side).grip[0])
        if len(held) == 2:
            low, high = self.navigator.limits()
            scale = current[2]
            return two_hands(self.anchors["left"], self.anchors["right"],
                             frame.left.grip[0], frame.right.grip[0],
                             low / scale, high / scale)
        return None

    def turn_delta(self, frame):
        delta = None
        for side in HANDS:
            hand = frame.hand(side)
            x = hand.stick[0] if hand.active else 0.0
            if self.armed[side] and abs(x) >= STICK_PRESS:
                self.armed[side] = False
                if not self.anchors and delta is None:
                    angle = -TURN_ANGLE if x > 0.0 else TURN_ANGLE
                    delta = turn_around(frame.head[0], angle)
                    self.turns += 1
            elif abs(x) <= STICK_RELEASE:
                self.armed[side] = True
        return delta

    def update(self, frame, events):
        if not self.available():
            return events
        current = self.navigator.get()
        if self.home is None:
            self.home = current
        rest = self.handle(frame, events)
        current = self.navigator.get()
        delta = self.grab_delta(frame, current) or self.turn_delta(frame)
        if delta is not None:
            self.navigator.set(sim_compose(delta, current))
        return rest

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.02)

    def cancel(self):
        self.anchors.clear()

    def view(self):
        current = self.navigator.get() if self.navigator is not None else None
        return {
            "world_hands": sorted(self.anchors),
            "nav_scale": None if current is None else current[2],
        }
