import math

from . import holds, mathx, twohand
from .holds import Hold, hand_pose
from .inputs import HANDS

PUSH_DEADZONE = 0.2
PUSH_RATE = 1.5


class GrabTool:
    def __init__(self, scene, commands, haptics=None, reach=0.12, log=None):
        self.scene = scene
        self.commands = commands
        self.haptics = haptics
        self.reach = reach
        self.log = log
        self.held = {}
        self.pair = None
        self.near = {}
        self.ray = {}

    def held_names(self):
        return {item[0] for hold in self.held.values() for item in hold.items}

    def update(self, frame, events):
        target = self.scene.sculpt_target() or self.scene.edit_target()
        rest = [event for event in events if not self.handle(frame, event, target)]
        for side, hold in self.held.items():
            if self.pair is not None and self.pair.holder == side:
                self.follow_pair(frame)
            else:
                self.follow(frame, side, hold)
        self.hover(frame, target)
        return rest

    def reachable(self, frame, side, target):
        point = frame.hand(side).grip[0]
        limit = self.reach * frame.scale()
        if target is None:
            return self.scene.nearest(point, limit)
        if self.scene.gap(target, point) <= limit:
            return target
        return self.scene.nearest_image(point, limit)

    def handle(self, frame, event, target):
        side = event.hand
        hand = frame.hand(side)
        if event.button == "squeeze" and self.pair is not None and self.pair.helper == side:
            if not event.pressed:
                self.end_pair(frame)
            return True
        if event.pressed and side not in self.held:
            if event.button == "squeeze":
                name = self.reachable(frame, side, target)
                if self.held and self.pair is None and (name is None or name in self.held_names()):
                    return self.start_pair(frame, side)
                return name is not None and self.start(frame, side, "squeeze", name, target)
            if event.button == "trigger":
                name = self.scene.pick(hand.aim[0], mathx.pose_forward(hand.aim))
                if name is None:
                    if self.scene.selected():
                        self.commands.run("select.none")
                    return True
                self.start(frame, side, "trigger", name)
                return True
            return False
        hold = self.held.get(side)
        if not event.pressed and hold is not None and hold.button == event.button:
            self.finish(frame, side)
            return True
        return False

    def start(self, frame, side, button, name, target=None):
        if name in self.held_names():
            return False
        selection = [name] if target is not None else self.scene.selected()
        if name not in selection:
            self.commands.run("select.only", name=name)
            selection = [name]
        busy = self.held_names()
        inverse = mathx.pose_inv(hand_pose(frame.hand(side), button))
        hold = Hold(button, last_t=frame.t, local=target is not None)
        for item in selection:
            if item in busy:
                continue
            start = self.scene.get_pose(item)
            scale = self.scene.get_scale(item)
            hold.items.append((item, mathx.pose_mul(inverse, start), start, scale))
        self.held[side] = hold
        self.pulse(side, 0.4)
        return True

    def start_pair(self, frame, helper):
        holder = next(iter(self.held))
        hold = self.held[holder]
        hold.scaled = True
        items = [(n, self.scene.get_pose(n), self.scene.get_scale(n)) for n, _, _, _ in hold.items]
        self.pair = twohand.Pair(holder, helper, frame.hand(holder).grip[0],
                                 frame.hand(helper).grip[0], items)
        self.pulse(helper, 0.3)
        return True

    def follow_pair(self, frame):
        pair = self.pair
        transform = twohand.pair_transform(pair.a0, pair.b0, frame.hand(pair.holder).grip[0],
                                           frame.hand(pair.helper).grip[0])
        pair.ratio = transform[3]
        for name, pose, scale in pair.items:
            loc, rot, new_scale = twohand.apply(transform, pose[0], pose[1], scale)
            self.scene.set_transform(name, loc, rot, new_scale)

    def end_pair(self, frame):
        hold = self.held[self.pair.holder]
        inverse = mathx.pose_inv(hand_pose(frame.hand(self.pair.holder), hold.button))
        hold.items = [(n, mathx.pose_mul(inverse, self.scene.get_pose(n)), start, scale)
                      for n, _, start, scale in hold.items]
        self.pair = None

    def follow(self, frame, side, hold):
        hand = frame.hand(side)
        if hold.button == "trigger":
            push = hand.stick[1]
            dt = max(0.0, frame.t - hold.last_t)
            if abs(push) > PUSH_DEADZONE and dt > 0.0:
                factor = math.exp(push * PUSH_RATE * dt)
                hold.items = [(n, (mathx.mul(off[0], factor), off[1]), s, sc)
                              for n, off, s, sc in hold.items]
        hold.last_t = frame.t
        pose = hand_pose(hand, hold.button)
        for name, offset, _, _ in hold.items:
            self.scene.set_pose(name, mathx.pose_mul(pose, offset))

    def finish(self, frame, side):
        if self.pair is not None and self.pair.holder == side:
            self.pair = None
        holds.commit(self.scene, self.commands, self.log, self.held.pop(side))
        self.pulse(side, 0.2)

    def hover(self, frame, target):
        for side in HANDS:
            hand = frame.hand(side)
            if side in self.held or not hand.active:
                self.near.pop(side, None)
                self.ray.pop(side, None)
                continue
            near = self.reachable(frame, side, target)
            ray = None if target is not None else self.scene.pick(hand.aim[0],
                                                                    mathx.pose_forward(hand.aim))
            for store, name in ((self.near, near), (self.ray, ray)):
                if name is None:
                    store.pop(side, None)
                else:
                    store[side] = name

    def busy(self):
        return bool(self.held)

    def drop(self):
        self.held.clear()
        self.pair = None

    def interrupt(self):
        if any(hold.local for hold in self.held.values()):
            self.cancel()
            return True
        self.drop()
        return False

    def cancel(self):
        for hold in self.held.values():
            for name, _, start, scale in hold.items:
                self.scene.set_transform(name, start[0], start[1], scale)
        self.drop()
        self.near.clear()
        self.ray.clear()

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def view(self):
        return {
            "near": dict(self.near),
            "ray": dict(self.ray),
            "held": {side: [item[0] for item in hold.items] for side, hold in self.held.items()},
            "held_by": {side: hold.button for side, hold in self.held.items()},
            "scaling": {} if self.pair is None else {self.pair.helper: self.pair.ratio},
        }
