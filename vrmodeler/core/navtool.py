from . import mathx, pivot
from .inputs import HANDS
from .navigation import one_hand, sim_apply, sim_compose, turn_around, two_hands, yaw_of

TURN_HAND = "right"
SPEED_FLOOR = 0.3
ACCEL = 3.0
GAIN_MAX = 6.0
SMOOTHING = 0.3
NO_TURN = (mathx.ORIGIN, mathx.IDENTITY_Q, 1.0)


class NavigationTool:
    def __init__(self, navigator, haptics=None, boost=1.0, scale_world=False, center=None, start=None):
        self.navigator = navigator
        self.haptics = haptics
        self.boost = boost
        self.scale_world = scale_world
        self.center = center or (lambda: mathx.ORIGIN)
        self.start = start
        self.anchors = {}
        self.rots = {}
        self.axis = None
        self.home = None
        self.speed = 0.0
        self.gain = 1.0
        self.last_t = None

    def available(self):
        return self.navigator is not None and self.navigator.get() is not None

    def anchor(self, side, frame):
        grip = frame.hand(side).grip
        self.anchors[side], self.rots[side] = grip[0], grip[1]

    def reanchor(self, frame):
        for side in list(self.anchors):
            self.anchor(side, frame)
        self.speed = 0.0

    def handle(self, frame, events):
        rest = []
        for event in events:
            if event.button == "squeeze":
                if event.pressed:
                    self.anchor(event.hand, frame)
                    self.axis = self.center() if event.hand == TURN_HAND else self.axis
                    self.pulse(event.hand, 0.15)
                else:
                    self.anchors.pop(event.hand, None)
                    self.rots.pop(event.hand, None)
                self.reanchor(frame)
            else:
                rest.append(event)
        return rest

    def go_home(self, side):
        if self.available():
            if self.start is not None:
                self.start.apply()
            self.navigator.set(self.home)
            self.anchors.clear()
            self.rots.clear()
            self.pulse(side, 0.5)

    def one_hand_delta(self, side, frame, scale, dt):
        hand = frame.hand(side)
        anchor = self.anchors[side]
        current = hand.grip[0]
        moved = mathx.sub(current, anchor)
        if dt > 0.0:
            instant = mathx.length(moved) / scale / dt
            self.speed += (instant - self.speed) * SMOOTHING
        self.gain = min(GAIN_MAX, 1.0 + self.boost * ACCEL * max(0.0, self.speed - SPEED_FLOOR))
        turn = NO_TURN
        if side == TURN_HAND and self.axis is not None:
            angle = -yaw_of(mathx.q_mul(hand.grip[1], mathx.q_conj(self.rots[side])))
            turn = turn_around(self.axis, angle)
        move = mathx.mul(one_hand(anchor, current)[0], self.gain)
        delta = (mathx.add(turn[0], move), turn[1], 1.0)
        self.anchors[side] = sim_apply(delta, current)
        self.rots[side] = mathx.q_normalize(mathx.q_mul(delta[1], hand.grip[1]))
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

    def update(self, frame, events):
        if not self.available():
            return events
        dt = 0.0 if self.last_t is None else max(0.0, frame.t - self.last_t)
        self.last_t = frame.t
        current = self.navigator.get()
        if self.home is None:
            self.home = current
            if self.start is not None:
                self.start.apply()
        if self.start is not None and self.anchors:
            self.start.stop()
        elif self.start is not None:
            self.start.update(frame)
        rest = self.handle(frame, events)
        current = self.navigator.get()
        delta = self.grab_delta(frame, current, dt)
        if delta is not None:
            self.navigator.set(sim_compose(delta, current))
        return rest

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.02)

    def cancel(self):
        self.anchors.clear()
        self.rots.clear()

    def turning(self):
        return list(self.anchors) == [TURN_HAND] and self.axis is not None

    def view(self):
        current = self.navigator.get() if self.navigator is not None else None
        out = {
            "world_hands": sorted(self.anchors),
            "nav_scale": None if current is None else current[2],
            "grab_gain": self.gain,
            "nav_pivot": [],
        }
        if current is not None and self.turning():
            out["nav_pivot"] = [{"point": self.axis, "size": pivot.SIZE * current[2]}]
        return out
