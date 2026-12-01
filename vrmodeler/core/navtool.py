import math

from . import mathx
from .inputs import HANDS
from .navigation import one_hand, sim_compose, turn_around, two_hands

TURN_ANGLE = math.radians(30.0)
TURN_HAND = "right"
FLY_HAND = "left"
STICK_PRESS = 0.7
STICK_RELEASE = 0.3
FLY_DEADZONE = 0.15
SPEED_FLOOR = 0.3
ACCEL = 3.0
GAIN_MAX = 6.0
SMOOTHING = 0.3
UP = (0.0, 0.0, 1.0)


def stick_curve(value):
    size = abs(value)
    if size <= FLY_DEADZONE:
        return 0.0
    return math.copysign(((size - FLY_DEADZONE) / (1.0 - FLY_DEADZONE)) ** 2, value)


class NavigationTool:
    def __init__(self, navigator, haptics=None, boost=1.0, fly_speed=1.5, busy=None,
                 scale_world=False):
        self.navigator = navigator
        self.haptics = haptics
        self.boost = boost
        self.fly_speed = fly_speed
        self.busy = busy or (lambda side: False)
        self.scale_world = scale_world
        self.anchors = {}
        self.armed = True
        self.home = None
        self.turns = 0
        self.speed = 0.0
        self.gain = 1.0
        self.last_t = None

    def available(self):
        return self.navigator is not None and self.navigator.get() is not None

    def reanchor(self, frame):
        for side in list(self.anchors):
            self.anchors[side] = frame.hand(side).grip[0]
        self.speed = 0.0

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

    def one_hand_delta(self, side, frame, scale, dt):
        anchor = self.anchors[side]
        current = frame.hand(side).grip[0]
        moved = mathx.sub(current, anchor)
        if dt > 0.0:
            instant = mathx.length(moved) / scale / dt
            self.speed += (instant - self.speed) * SMOOTHING
        self.gain = min(GAIN_MAX, 1.0 + self.boost * ACCEL * max(0.0, self.speed - SPEED_FLOOR))
        delta = one_hand(anchor, current)
        delta = (mathx.mul(delta[0], self.gain), delta[1], delta[2])
        self.anchors[side] = mathx.add(current, delta[0])
        return delta

    def grab_delta(self, frame, current, dt):
        held = [side for side in HANDS if side in self.anchors]
        if len(held) == 1:
            return self.one_hand_delta(held[0], frame, current[2], dt)
        if len(held) == 2:
            low, high = self.navigator.limits()
            scale = current[2]
            limits = (low / scale, high / scale) if self.scale_world else (1.0, 1.0)
            return two_hands(self.anchors["left"], self.anchors["right"],
                             frame.left.grip[0], frame.right.grip[0], *limits)
        return None

    def turn_delta(self, frame):
        hand = frame.hand(TURN_HAND)
        x = hand.stick[0] if hand.active else 0.0
        if self.armed and abs(x) >= STICK_PRESS:
            self.armed = False
            if not self.anchors:
                self.turns += 1
                angle = -TURN_ANGLE if x > 0.0 else TURN_ANGLE
                return turn_around(frame.head[0], angle)
        elif abs(x) <= STICK_RELEASE:
            self.armed = True
        return None

    def fly_delta(self, frame, scale, dt):
        hand = frame.hand(FLY_HAND)
        if self.anchors or not hand.active or self.busy(FLY_HAND) or dt <= 0.0:
            return None
        forward_amount = stick_curve(hand.stick[1])
        side_amount = stick_curve(hand.stick[0])
        if forward_amount == 0.0 and side_amount == 0.0:
            return None
        forward = mathx.pose_forward(hand.aim)
        right = mathx.normalize(mathx.cross(forward, UP))
        velocity = mathx.add(mathx.mul(forward, forward_amount), mathx.mul(right, side_amount))
        step = self.fly_speed * scale * dt
        return (mathx.mul(velocity, step), mathx.IDENTITY_Q, 1.0)

    def update(self, frame, events):
        if not self.available():
            return events
        dt = 0.0 if self.last_t is None else max(0.0, frame.t - self.last_t)
        self.last_t = frame.t
        current = self.navigator.get()
        if self.home is None:
            self.home = current
        rest = self.handle(frame, events)
        current = self.navigator.get()
        grab = self.grab_delta(frame, current, dt)
        turn = self.turn_delta(frame)
        delta = grab or turn or self.fly_delta(frame, current[2], dt)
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
            "grab_gain": self.gain,
        }
