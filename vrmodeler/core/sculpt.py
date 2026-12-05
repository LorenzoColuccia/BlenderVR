import math
from dataclasses import dataclass

from . import brushes, mathx, sculpt_view, sphere_touch, stabilizer
from .inputs import POINTERS
from .toolstate import BRUSH, ToolState

SPACING = 0.25
MIN_RADIUS = 0.003
MAX_RADIUS = 0.5
RADIUS_RATE = 1.2
STICK_DEADZONE = 0.2
RADIUS_HAND = "right"
MIN_PRESSURE = 0.05


@dataclass
class Stroke:
    normal: tuple
    last: tuple = None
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
        self.centers = {}
        self.touches = {}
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
            for store in (self.centers, self.touches, self.pulls, self.normals):
                store.clear()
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
            self.carry(frame, side, stroke)
        return rest

    def distance(self):
        return self.tools.brush_distance * self.scale

    def probe(self, center):
        return sphere_touch.probe(self.scene, center, self.world_radius(), MIN_RADIUS * self.scale)

    def carry(self, frame, side, stroke):
        raw = ray_point(frame.hand(side), self.distance())
        center = raw
        if stroke.rope is not None:
            self.pulls[side] = raw
            center = stroke.rope.follow(raw, self.stabilize * self.scale)
        touch = self.touches[side] = self.probe(center)
        self.centers[side] = center
        if touch is None:
            return
        self.anchor = touch.point
        if stroke.last is None or (mathx.distance(touch.point, stroke.last)
                                   >= SPACING * touch.footprint):
            self.dab(frame, side, stroke, touch)

    def toggle_stabilize(self):
        if self.stabilize > 0.0:
            self.previous, self.stabilize = self.stabilize, 0.0
        else:
            self.stabilize = self.previous or stabilizer.DEFAULT_LENGTH
        return self.stabilize

    def aim(self, frame):
        self.pulls = {}
        for side in POINTERS:
            hand = frame.hand(side)
            if not hand.active:
                for store in (self.centers, self.touches, self.normals):
                    store.pop(side, None)
                continue
            self.centers[side] = ray_point(hand, self.distance())
            if side in self.strokes:
                self.normals[side] = self.strokes[side].normal
                continue
            touch = self.touches[side] = self.probe(self.centers[side])
            self.normals[side] = touch.normal if touch else mathx.mul(mathx.pose_forward(hand.aim), -1.0)
            if touch and not self.busy(side):
                self.anchor = touch.point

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
        center = ray_point(frame.hand(side), self.distance())
        touch = self.touches.get(side)
        normal = self.normals.get(side, mathx.mul(mathx.pose_forward(frame.hand(side).aim), -1.0))
        rope = None
        if self.stabilize > 0.0 and brushes.follows_rope(self.scene.sculpt_brush()):
            rope = stabilizer.Rope(center)
        self.strokes[side] = stroke = Stroke(normal=normal, rope=rope)
        if touch is not None:
            self.dab(frame, side, stroke, touch)

    def dab(self, frame, side, stroke, touch):
        pressure = max(MIN_PRESSURE, frame.hand(side).trigger)
        if stroke.last is None:
            stroke.normal = touch.normal
        points = brushes.points(self.scene.sculpt_brush(), stroke.last or touch.point, touch.point,
                                stroke.dabs + stroke.failed)
        ok = self.scene.sculpt_dab(points, pressure, touch.footprint, sphere_touch.eye(touch),
                                   self.stroke_mode())
        stroke.last = touch.point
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
        return "ready" if self.touches.get(side) else "miss"

    def view(self):
        return sculpt_view.build(self)
