import math
from dataclasses import dataclass

from . import brushes, mathx, stabilizer
from .inputs import POINTERS
from .toolstate import BRUSH, ToolState

DEFAULT_REACH = 0.5
SPACING = 0.25
MIN_RADIUS = 0.003
MAX_RADIUS = 0.5
RADIUS_RATE = 1.2
STICK_DEADZONE = 0.2
RADIUS_HAND = "right"
MIN_PRESSURE = 0.05


@dataclass
class Stroke:
    last: tuple
    reach: float
    normal: tuple
    dabs: int = 0
    failed: int = 0
    rope: object = None


def ray_point(hand, reach):
    return mathx.add(hand.aim[0], mathx.mul(mathx.pose_forward(hand.aim), reach))


class SculptTool:
    def __init__(self, scene, log, note=None, radius=0.05, tools=None, busy=None, stabilize=0.0):
        self.scene = scene
        self.busy = busy or (lambda side: False)
        self.anchor = None
        self.tools = tools or ToolState()
        self.log = log
        self.note = note
        self.radius = radius
        self.stabilize = stabilizer.clean(stabilize)
        self.previous = 0.0
        self.strokes = {}
        self.reach = {}
        self.tips = {}
        self.pulls = {}
        self.normals = {}
        self.scale = 1.0
        self.last_t = None
        self.total_dabs = 0
        self.total_failed = 0
        self.stroke_count = 0
        self.stroke_mode = lambda: "NORMAL"

    def active(self):
        return self.tools.tool == BRUSH and self.scene.sculpt_target() is not None

    def update(self, frame, events):
        dt = 0.0 if self.last_t is None else max(0.0, frame.t - self.last_t)
        self.last_t = frame.t
        self.scale = frame.scale()
        if not self.active():
            self.tips.clear()
            self.pulls.clear()
            self.reach.clear()
            self.normals.clear()
            for side in list(self.strokes):
                self.end(side)
            return events
        self.aim(frame)
        rest = []
        for event in events:
            if event.button != "trigger":
                rest.append(event)
            elif event.pressed and event.hand not in self.strokes:
                self.begin(frame, event.hand)
            elif not event.pressed and event.hand in self.strokes:
                self.end(event.hand)
        self.resize(frame.hand(RADIUS_HAND), dt)
        for side, stroke in list(self.strokes.items()):
            tip = self.follow(frame, side, stroke)
            self.tips[side] = tip
            self.anchor = tip
            if mathx.distance(tip, stroke.last) >= SPACING * self.world_radius():
                self.dab(frame, side, tip)
                stroke.last = tip
        return rest

    def follow(self, frame, side, stroke):
        raw = ray_point(frame.hand(side), stroke.reach)
        if stroke.rope is None:
            return raw
        self.pulls[side] = raw
        return stroke.rope.follow(raw, self.stabilize * self.scale)

    def toggle_stabilize(self):
        if self.stabilize > 0.0:
            self.previous, self.stabilize = self.stabilize, 0.0
        else:
            self.stabilize = self.previous or stabilizer.DEFAULT_LENGTH
        return self.stabilize

    def aim(self, frame):
        self.tips = {}
        self.pulls = {}
        for side in POINTERS:
            hand = frame.hand(side)
            if not hand.active:
                self.reach.pop(side, None)
                self.normals.pop(side, None)
                continue
            forward = mathx.pose_forward(hand.aim)
            if side in self.strokes:
                self.normals[side] = self.strokes[side].normal
            else:
                hit = self.scene.sculpt_hit(hand.aim[0], forward)
                if hit is None:
                    self.reach.pop(side, None)
                    self.normals[side] = mathx.mul(forward, -1.0)
                else:
                    self.reach[side], self.normals[side] = hit
                    if not self.busy(side):
                        self.anchor = ray_point(hand, hit[0])
            self.tips[side] = ray_point(hand, self.reach.get(side, DEFAULT_REACH * self.scale))

    def world_radius(self):
        return self.radius * self.scale

    def resize(self, hand, dt):
        y = hand.stick[1] if hand.active else 0.0
        if abs(y) > STICK_DEADZONE and dt > 0.0:
            self.radius *= math.exp(y * RADIUS_RATE * dt)
            self.radius = min(MAX_RADIUS, max(MIN_RADIUS, self.radius))

    def begin(self, frame, side):
        if not self.strokes:
            self.scene.sculpt_begin()
        reach = self.reach.get(side, DEFAULT_REACH * self.scale)
        tip = ray_point(frame.hand(side), reach)
        normal = self.normals.get(side, mathx.mul(mathx.pose_forward(frame.hand(side).aim), -1.0))
        rope = None
        if self.stabilize > 0.0 and brushes.follows_rope(self.scene.sculpt_brush()):
            rope = stabilizer.Rope(tip)
        self.strokes[side] = Stroke(last=tip, reach=reach, normal=normal, rope=rope)
        self.dab(frame, side, tip)

    def dab(self, frame, side, tip):
        hand = frame.hand(side)
        stroke = self.strokes[side]
        pressure = max(MIN_PRESSURE, hand.trigger)
        points = brushes.points(self.scene.sculpt_brush(), stroke.last, tip,
                                stroke.dabs + stroke.failed)
        ok = self.scene.sculpt_dab(points, pressure, self.world_radius(), hand.aim[0],
                                   self.stroke_mode())
        if ok:
            stroke.dabs += 1
            self.total_dabs += 1
        else:
            stroke.failed += 1
            self.total_failed += 1

    def end(self, side):
        stroke = self.strokes.pop(side)
        self.stroke_count += 1
        self.log.push("stroke", stroke.dabs)
        if self.note is not None:
            data = {"hand": side, "dabs": stroke.dabs, "failed": stroke.failed}
            if stroke.rope is not None:
                data["rope_cm"] = round(self.stabilize * 100.0, 2)
            self.note("stroke", data)
        if not self.strokes:
            self.scene.sculpt_end()

    def cancel(self):
        for side in list(self.strokes):
            self.end(side)

    def state(self, side):
        if side in self.strokes:
            return "active"
        return "ready" if side in self.reach else "miss"

    def brush_view(self, side, tip):
        item = {"side": side, "center": tip, "normal": self.normals[side],
                "radius": self.world_radius(), "state": self.state(side),
                "invert": self.stroke_mode() == "INVERT"}
        if side in self.pulls:
            item["pull"] = self.pulls[side]
        return item

    def view(self):
        if not self.tips:
            return {"brushes": [], "sculpt": None}
        look = self.scene.brush_look()
        return {
            "brushes": [dict(self.brush_view(side, tip), **look) for side, tip in self.tips.items()],
            "sculpt": {"radius_cm": self.radius * 100.0, "strokes": self.stroke_count,
                       "dabs": self.total_dabs, "failed": self.total_failed},
        }
