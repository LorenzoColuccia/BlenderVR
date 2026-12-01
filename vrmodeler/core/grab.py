from . import mathx
from .inputs import HANDS


class GrabTool:
    button = "squeeze"

    def __init__(self, scene, commands, haptics=None, reach=0.12):
        self.scene = scene
        self.commands = commands
        self.haptics = haptics
        self.reach = reach
        self.held = {}
        self.hover = {}

    def target(self, hand):
        name = self.scene.nearest(hand.grip[0], self.reach)
        if name is None:
            name = self.scene.pick(hand.aim[0], mathx.pose_forward(hand.aim))
        return name

    def update(self, frame, events):
        for event in events:
            if event.button != self.button:
                continue
            hand = frame.hand(event.hand)
            if event.pressed:
                self.start(event.hand, hand)
            else:
                self.finish(event.hand, hand)
        for side, (name, offset, _) in self.held.items():
            self.scene.set_pose(name, mathx.pose_mul(frame.hand(side).grip, offset))
        for side in HANDS:
            hand = frame.hand(side)
            if side in self.held or not hand.active:
                self.hover.pop(side, None)
                continue
            name = self.target(hand)
            if name is None:
                self.hover.pop(side, None)
            else:
                self.hover[side] = name

    def start(self, side, hand):
        name = self.target(hand)
        if name is None or any(h[0] == name for h in self.held.values()):
            return
        start = self.scene.get_pose(name)
        offset = mathx.pose_mul(mathx.pose_inv(hand.grip), start)
        self.held[side] = (name, offset, start)
        self.scene.select(name)
        self.pulse(side, 0.4)

    def finish(self, side, hand):
        item = self.held.pop(side, None)
        if item is None:
            return
        name, offset, _ = item
        final = mathx.pose_mul(hand.grip, offset)
        self.commands.run("object.set_pose", name=name, loc=final[0], rot=final[1])
        self.pulse(side, 0.2)

    def cancel(self):
        for name, _, start in self.held.values():
            self.scene.set_pose(name, start)
        self.held.clear()
        self.hover.clear()

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def view(self):
        return {
            "hover": dict(self.hover),
            "held": {side: item[0] for side, item in self.held.items()},
        }
