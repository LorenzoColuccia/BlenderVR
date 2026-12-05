from dataclasses import dataclass, field

from . import mathx

HANDS = ("left", "right")
POINTERS = ("right",)
BUTTONS = ("trigger", "squeeze", "a", "b", "stick_click")


@dataclass(slots=True)
class Hand:
    grip: tuple = mathx.IDENTITY_POSE
    aim: tuple = mathx.IDENTITY_POSE
    trigger: float = 0.0
    squeeze: float = 0.0
    a: float = 0.0
    b: float = 0.0
    stick_click: float = 0.0
    stick: tuple = (0.0, 0.0)
    active: bool = False

    def value(self, button):
        return getattr(self, button)

    def copy(self):
        return Hand(self.grip, self.aim, self.trigger, self.squeeze, self.a,
                    self.b, self.stick_click, self.stick, self.active)


@dataclass(slots=True)
class Frame:
    t: float = 0.0
    head: tuple = mathx.IDENTITY_POSE
    left: Hand = field(default_factory=Hand)
    right: Hand = field(default_factory=Hand)
    nav: tuple = None

    def hand(self, side):
        if side == "left":
            return self.left
        if side == "right":
            return self.right
        raise ValueError(f"unknown hand: {side}")

    def copy(self, t=None):
        return Frame(self.t if t is None else t, self.head,
                     self.left.copy(), self.right.copy(), self.nav)

    def scale(self):
        return 1.0 if self.nav is None else self.nav[2]


@dataclass(frozen=True, slots=True)
class ButtonEvent:
    hand: str
    button: str
    pressed: bool


class Buttons:
    def __init__(self, press=0.6, release=0.35):
        if not 0.0 <= release < press <= 1.0:
            raise ValueError("thresholds must satisfy 0 <= release < press <= 1")
        self.press = press
        self.release = release
        self.down = {(h, b): False for h in HANDS for b in BUTTONS}

    def update(self, frame):
        events = []
        for side in HANDS:
            hand = frame.hand(side)
            for button in BUTTONS:
                value = hand.value(button) if hand.active else 0.0
                was = self.down[(side, button)]
                now = value > self.release if was else value >= self.press
                if now != was:
                    self.down[(side, button)] = now
                    events.append(ButtonEvent(side, button, now))
        return events

    def is_down(self, side, button):
        return self.down[(side, button)]

    def release_all(self):
        events = [ButtonEvent(h, b, False) for (h, b), d in self.down.items() if d]
        for key in self.down:
            self.down[key] = False
        return events
