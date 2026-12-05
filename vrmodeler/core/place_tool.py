from . import mathx
from .inputs import POINTERS
from .sculpt import RADIUS_HAND, ray_point

REACH = 0.3
FLASH = 0.25
RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)


class PlaceTool:
    def __init__(self, scene, log, sculpt, tools, haptics=None, note=None):
        self.scene = scene
        self.log = log
        self.sculpt = sculpt
        self.tools = tools
        self.haptics = haptics
        self.note = note
        self.ghost = {}
        self.flash = {}
        self.now = 0.0
        self.last_t = None
        self.placed = 0
        self.failed = 0

    def active(self):
        return self.tools.place is not None and self.scene.current_mode() == "OBJECT"

    def update(self, frame, events):
        dt = 0.0 if self.last_t is None else max(0.0, frame.t - self.last_t)
        self.last_t = frame.t
        self.now = frame.t
        if not self.active():
            self.cancel()
            return events
        self.sculpt.resize(frame.hand(RADIUS_HAND), dt)
        self.aim(frame)
        rest = []
        for event in events:
            if event.button != "trigger" or event.hand not in self.ghost:
                rest.append(event)
            elif event.pressed:
                self.place(event.hand)
        return rest

    def aim(self, frame):
        self.ghost = {}
        for side in POINTERS:
            hand = frame.hand(side)
            if hand.active:
                rotation = hand.aim[1]
                self.ghost[side] = {
                    "center": ray_point(hand, REACH * self.sculpt.scale),
                    "axes": (mathx.q_rotate(rotation, RIGHT), mathx.pose_forward(hand.aim),
                             mathx.q_rotate(rotation, UP))}

    def size(self):
        return 2.0 * self.sculpt.world_radius()

    def place(self, side):
        ghost = self.ghost[side]
        kind, sign = self.tools.place, self.tools.place_sign
        done, text, steps = self.scene.place_shape(kind, sign, ghost["center"], ghost["axes"],
                                                   self.size())
        self.log.push("place", steps)
        self.tools.place_note = text
        self.placed += 1 if done else 0
        self.failed += 0 if done else 1
        if done:
            self.flash[side] = self.now
        if self.haptics is not None:
            self.haptics(side, 0.6 if done else 0.1, 0.03)
        if self.note is not None:
            self.note("place", {"kind": kind, "sign": sign, "size": self.size(),
                                "done": bool(done)})

    def cancel(self):
        self.ghost = {}

    def view(self):
        out = []
        for side, ghost in self.ghost.items():
            shown = self.now - self.flash.get(side, -FLASH) < FLASH
            out.append({"side": side, "kind": self.tools.place, "sign": self.tools.place_sign,
                        "center": ghost["center"], "axes": ghost["axes"], "size": self.size(),
                        "state": "placed" if shown else "ready"})
        return {"places": out}
