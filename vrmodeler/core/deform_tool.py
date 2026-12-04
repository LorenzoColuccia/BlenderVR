import math

from . import deform_lines, mathx
from .inputs import POINTERS
from .sculpt import RADIUS_HAND, ray_point
from .toolstate import DEFORM, ToolState

PROBE_EVERY = 3
MOVED = 1e-6
TURNED = 1e-4
NO_GEOMETRY = "Nothing inside the sphere"


class DeformTool:
    def __init__(self, scene, log, sculpt, tools=None, haptics=None, note=None):
        self.scene = scene
        self.log = log
        self.sculpt = sculpt
        self.tools = tools or ToolState()
        self.haptics = haptics
        self.note = note
        self.stroke = None
        self.balls = {}
        self.turns = {}
        self.counts = {}
        self.last_t = None
        self.tick = 0
        self.grabbed = 0
        self.missed = 0

    def active(self):
        return self.tools.tool == DEFORM and self.scene.sculpt_target() is not None

    def update(self, frame, events):
        dt = 0.0 if self.last_t is None else max(0.0, frame.t - self.last_t)
        self.last_t = frame.t
        if not self.active():
            self.cancel()
            return events
        if self.stroke is None:
            self.sculpt.resize(frame.hand(RADIUS_HAND), dt)
        self.aim(frame)
        rest = []
        for event in events:
            if event.button != "trigger":
                rest.append(event)
            elif event.pressed and self.stroke is None and event.hand in self.balls:
                self.begin(event.hand)
            elif not event.pressed and self.stroke is not None and self.stroke["side"] == event.hand:
                self.finish()
        self.follow()
        return rest

    def aim(self, frame):
        reach = self.tools.deform_distance * self.sculpt.scale
        self.balls = {side: ray_point(frame.hand(side), reach)
                      for side in POINTERS if frame.hand(side).active}
        self.turns = {side: frame.hand(side).aim[1] for side in self.balls}
        if self.stroke is not None and self.stroke["side"] not in self.balls:
            self.finish()
        self.tick += 1
        if self.tick % PROBE_EVERY == 1 or set(self.counts) != set(self.balls):
            radius = self.sculpt.world_radius()
            self.counts = {side: self.scene.deform_probe(center, radius)
                           for side, center in self.balls.items()}

    def begin(self, side):
        center = self.balls[side]
        count = self.scene.deform_begin(center, self.sculpt.world_radius(), self.tools.deform_strength)
        if not count:
            self.tools.note = self.scene.deform_why() or NO_GEOMETRY
            self.missed += 1
            self.pulse(side, 0.1)
            return
        turn = self.turns[side]
        self.stroke = {"side": side, "start": center, "count": count, "last": center,
                       "turn": turn, "last_turn": turn, "rotate": self.tools.deform_rotate}
        self.tools.note = None
        self.pulse(side, 0.25)

    def follow(self):
        stroke = self.stroke
        if stroke is None:
            return
        side = stroke["side"]
        center, turn = self.balls[side], self.turns[side]
        moved = mathx.distance(center, stroke["last"]) > MOVED
        turned = stroke["rotate"] and mathx.q_angle(stroke["last_turn"], turn) > TURNED
        if moved or turned:
            self.scene.deform_move(center, self.rotation(stroke, turn))
            stroke["last"], stroke["last_turn"] = center, turn

    def rotation(self, stroke, turn):
        if not stroke["rotate"]:
            return mathx.IDENTITY_Q
        delta = mathx.q_normalize(mathx.q_mul(turn, mathx.q_conj(stroke["turn"])))
        return delta if delta[0] >= 0.0 else tuple(-c for c in delta)

    def finish(self):
        stroke, self.stroke = self.stroke, None
        done, text, steps = self.scene.deform_end()
        self.log.push("deform", steps)
        if text:
            self.tools.note = text
        self.grabbed += 1 if done else 0
        self.counts.pop(stroke["side"], None)
        self.pulse(stroke["side"], 0.5 if done else 0.1)
        if self.note is not None:
            angle = mathx.q_angle(stroke["turn"], stroke["last_turn"]) if stroke["rotate"] else 0.0
            self.note("deform", {"hand": stroke["side"], "vertices": stroke["count"],
                                 "moved_cm": round(100.0 * mathx.distance(stroke["start"], stroke["last"]), 2),
                                 "turned_deg": round(math.degrees(angle), 1), "done": bool(done)})

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def cancel(self):
        if self.stroke is not None:
            self.finish()
        self.balls = {}
        self.turns = {}
        self.counts = {}

    def view(self):
        radius = self.sculpt.world_radius()
        out = []
        for side, center in self.balls.items():
            active = self.stroke is not None and self.stroke["side"] == side
            state = "active" if active else ("ready" if self.counts.get(side) else "miss")
            axes = tuple(mathx.q_rotate(self.turns[side], axis) for axis in deform_lines.AXES)
            out.append({"side": side, "center": center, "radius": radius, "state": state,
                        "count": self.counts.get(side, 0), "axes": axes})
        return {"spheres": out}
