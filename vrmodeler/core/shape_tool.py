import time

from . import clay_flow, mathx, shape_path, shapes, stabilizer
from .inputs import POINTERS
from .sculpt import RADIUS_HAND, ray_point
from .toolstate import SHAPE, SHAPE_SIGNS, ToolState

REACH = 0.3
SPACING = 0.5
MIN_SPACING = 0.002
END_FRACTION = 0.2
FLOW_PULSE = 0.12
RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)


class ShapeTool:
    def __init__(self, scene, log, sculpt, tools=None, haptics=None, note=None):
        self.scene = scene
        self.log = log
        self.sculpt = sculpt
        self.tools = tools or ToolState()
        self.haptics = haptics
        self.note = note
        self.stroke = None
        self.ghost = {}
        self.last_t = None
        self.placed = 0
        self.failed = 0

    def active(self):
        if self.scene.sculpt_target() is not None:
            return self.tools.tool == SHAPE
        return self.tools.clay_new and self.scene.current_mode() == "OBJECT"

    def sign(self):
        if self.scene.sculpt_target() is None:
            return SHAPE_SIGNS[0]
        if self.sculpt.stroke_mode() == "INVERT":
            return SHAPE_SIGNS[1 - SHAPE_SIGNS.index(self.tools.sign)]
        return self.tools.sign

    def update(self, frame, events):
        dt = 0.0 if self.last_t is None else max(0.0, frame.t - self.last_t)
        self.last_t = frame.t
        if not self.active():
            self.cancel()
            return events
        hand = frame.hand(RADIUS_HAND)
        self.sculpt.resize(hand, dt)
        self.aim(frame)
        rest = []
        for event in events:
            if event.button != "trigger":
                rest.append(event)
            elif event.pressed and self.stroke is None and event.hand in self.ghost:
                self.begin(event.hand, frame.t)
            elif not event.pressed and self.stroke is not None and self.stroke["side"] == event.hand:
                self.finish(frame.t)
        self.follow(frame.t)
        return rest

    def aim(self, frame):
        self.ghost = {}
        for side in POINTERS:
            hand = frame.hand(side)
            if hand.active:
                self.ghost[side] = {"tip": self.tip(side, hand),
                                    "right": mathx.q_rotate(hand.aim[1], RIGHT),
                                    "up": mathx.q_rotate(hand.aim[1], UP)}
        if self.stroke is not None and self.stroke["side"] not in self.ghost:
            stroke, self.stroke = self.stroke, None
            self.close(stroke, False)

    def tip(self, side, hand):
        point = ray_point(hand, REACH * self.sculpt.scale)
        stroke = self.stroke
        if stroke is not None and stroke["side"] == side and stroke["rope"] is not None:
            return stroke["rope"].follow(point, self.sculpt.stabilize * self.sculpt.scale)
        return point

    def begin(self, side, now):
        ghost = self.ghost[side]
        radius = self.sculpt.world_radius()
        rope = None
        if self.sculpt.stabilize > 0.0:
            rope = stabilizer.Rope(ghost["tip"])
        self.stroke = stroke = {"side": side, "kind": self.tools.shape, "sign": self.sign(),
                                "radius": radius, "right": ghost["right"], "up": ghost["up"],
                                "spacing": max(SPACING * radius, MIN_SPACING * self.sculpt.scale),
                                "points": [ghost["tip"]], "flow": clay_flow.Flow(now), "total": 1,
                                "rope": rope}
        self.pulse(side, 0.2)
        self.deposit(stroke, now)

    def follow(self, now):
        stroke = self.stroke
        if stroke is None:
            return
        tip = self.ghost[stroke["side"]]["tip"]
        points = stroke["points"]
        if mathx.distance(tip, points[-1]) >= stroke["spacing"]:
            points.append(tip)
            stroke["total"] += 1
        if len(points) > shape_path.MAX_POINTS:
            stroke["points"] = points[::2] + ([points[-1]] if len(points) % 2 == 0 else [])
            stroke["spacing"] *= 2.0
        if not self.tools.clay_single and stroke["flow"].due(
                now, mathx.distance(tip, stroke["points"][0]), stroke["radius"]):
            self.reach(stroke)
            self.deposit(stroke, now)

    def reach(self, stroke):
        tip = self.ghost[stroke["side"]]["tip"]
        if mathx.distance(tip, stroke["points"][-1]) > END_FRACTION * stroke["spacing"]:
            stroke["points"].append(tip)
            stroke["total"] += 1

    def deposit(self, stroke, now):
        shape = shapes.build(stroke["kind"], stroke["points"], stroke["right"], stroke["up"],
                             stroke["radius"])
        flow = stroke["flow"]
        began = time.perf_counter()
        created = self.scene.sculpt_target() is None
        done, text = self.stamp(shape, stroke)
        flow.record(now, 0.0 if created else time.perf_counter() - began, done, text)
        stroke["points"] = stroke["points"][-1:]
        if done:
            self.pulse(stroke["side"], FLOW_PULSE)

    def stamp(self, shape, stroke):
        if self.scene.sculpt_target() is not None:
            return self.scene.shape_stamp(shape, stroke["sign"])
        flow = stroke["flow"]
        if flow.applied:
            return False, "Open Sculpt Mode to keep working"
        done, text, steps = self.scene.clay_create(shape, stroke["radius"], False)
        flow.steps += steps
        if done:
            self.tools.enter_clay()
            if self.scene.sculpt_target() is None:
                flow.stop(text)
        return done, text

    def finish(self, now):
        stroke, self.stroke = self.stroke, None
        flow = stroke["flow"]
        if not self.tools.clay_single:
            self.reach(stroke)
            if len(stroke["points"]) > 1 and flow.failure is None:
                self.deposit(stroke, now)
        self.close(stroke, True)

    def close(self, stroke, remesh):
        flow = stroke["flow"]
        steps, text = flow.steps, flow.failure
        if flow.applied:
            steps += self.scene.clay_commit()
            if remesh and self.tools.uniform and self.scene.sculpt_target() is not None:
                fixed, note = self.scene.clay_remesh()
                steps += 1 if fixed else 0
                text = text or note
        self.log.push("shape", steps)
        self.tools.note = text
        done = flow.applied > 0
        self.placed += 1 if done else 0
        self.failed += 0 if done else 1
        self.pulse(stroke["side"], 0.6 if done else 0.1)
        if self.note is not None:
            self.note("shape", {"kind": stroke["kind"], "sign": stroke["sign"],
                                "points": stroke["total"], "stamps": flow.applied, "done": done})

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def cancel(self):
        stroke, self.stroke = self.stroke, None
        self.ghost = {}
        if stroke is not None:
            self.close(stroke, False)

    def view(self):
        out = []
        for side, ghost in self.ghost.items():
            stroke = self.stroke if self.stroke is not None and self.stroke["side"] == side else None
            item = {"side": side, "center": ghost["tip"], "right": ghost["right"],
                    "up": ghost["up"], "kind": self.tools.shape, "sign": self.sign(),
                    "radius": self.sculpt.world_radius(), "state": "ready", "points": []}
            if stroke is not None and not self.tools.clay_single:
                item.update({key: stroke[key] for key in ("right", "up", "kind", "sign", "radius")},
                            state="active", points=stroke["points"] + [ghost["tip"]])
            out.append(item)
        return {"shapes": out}
