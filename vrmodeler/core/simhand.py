from . import mathx
from .inputs import BUTTONS, Frame

MIN_DEPTH = 0.05
MAX_DEPTH = 50.0


def hand_on_ray(origin, direction, depth, up=(0.0, 0.0, 1.0)):
    direction = mathx.normalize(direction)
    loc = mathx.add(origin, mathx.mul(direction, depth))
    pose = (loc, mathx.q_look(direction, up))
    return pose


class SimState:
    def __init__(self):
        self.frame = Frame()
        self.side = "right"
        self.depth = 0.6
        self.frame.right.active = True

    def switch_hand(self):
        self.side = "left" if self.side == "right" else "right"
        self.frame.hand(self.side).active = True

    def change_depth(self, factor):
        self.depth = min(MAX_DEPTH, max(MIN_DEPTH, self.depth * factor))

    def point(self, head, origin, direction, up):
        self.frame.head = head
        hand = self.frame.hand(self.side)
        pose = hand_on_ray(origin, direction, self.depth, up)
        hand.grip = pose
        hand.aim = pose

    def set_button(self, button, value):
        if button not in BUTTONS:
            raise ValueError(f"unknown button: {button}")
        setattr(self.frame.hand(self.side), button, 1.0 if value else 0.0)

    def active_hand(self):
        return self.frame.hand(self.side)

    def snapshot(self, t):
        return self.frame.copy(t)
