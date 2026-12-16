from . import mathx, shape_path, shapes
from .inputs import POINTERS
from .sculpt import RADIUS_HAND, ray_point
from .toolstate import SHAPE, SHAPE_SIGNS, ToolState

REACH = 0.3
SPACING = 0.5
MIN_SPACING = 0.002
END_FRACTION = 0.2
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
                self.begin(event.hand)
            elif not event.pressed and self.stroke is not None and self.stroke["side"] == event.hand:
                self.finish()
        self.follow()
        return rest

    def aim(self, frame):
        self.ghost = {}
        for side in POINTERS:
            hand = frame.hand(side)
            if hand.active:
                self.ghost[side] = {"tip": ray_point(hand, REACH * self.sculpt.scale),
                                    "right": mathx.q_rotate(hand.aim[1], RIGHT),
                                    "up": mathx.q_rotate(hand.aim[1], UP)}
        if self.stroke is not None and self.stroke["side"] not in self.ghost:
            self.stroke = None

    def begin(self, side):
        ghost = self.ghost[side]
        radius = self.sculpt.world_radius()
        self.stroke = {"side": side, "kind": self.tools.shape, "sign": self.sign(),
                       "radius": radius, "right": ghost["right"], "up": ghost["up"],
                       "spacing": max(SPACING * radius, MIN_SPACING * self.sculpt.scale),
                       "points": [ghost["tip"]]}
        self.pulse(side, 0.2)

    def follow(self):
        stroke = self.stroke
        if stroke is None:
            return
        tip = self.ghost[stroke["side"]]["tip"]
        points = stroke["points"]
        if mathx.distance(tip, points[-1]) >= stroke["spacing"]:
            points.append(tip)
        if len(points) > shape_path.MAX_POINTS:
            stroke["points"] = points[::2] + ([points[-1]] if len(points) % 2 == 0 else [])
            stroke["spacing"] *= 2.0

    def finish(self):
        stroke, self.stroke = self.stroke, None
        points = stroke["points"]
        tip = self.ghost[stroke["side"]]["tip"]
        if mathx.distance(tip, points[-1]) > END_FRACTION * stroke["spacing"]:
            points.append(tip)
        shape = shapes.build(stroke["kind"], points, stroke["right"], stroke["up"],
                             stroke["radius"])
        done, text, steps = self.apply(shape, stroke)
        self.log.push("shape", steps)
        self.tools.note = text
        self.placed += 1 if done else 0
        self.failed += 0 if done else 1
        self.pulse(stroke["side"], 0.6 if done else 0.1)
        if self.note is not None:
            self.note("shape", {"kind": stroke["kind"], "sign": stroke["sign"],
                                "points": len(points), "done": bool(done)})

    def apply(self, shape, stroke):
        uniform = self.tools.uniform
        if self.scene.sculpt_target() is None:
            done, text, steps = self.scene.clay_create(shape, stroke["radius"], uniform)
            if done:
                self.tools.enter_clay()
            return done, text, steps
        done, text, steps = self.scene.shape_apply(shape, stroke["sign"])
        if done and uniform:
            fixed, note = self.scene.clay_remesh()
            steps += 1 if fixed else 0
            text = text or note
        return done, text, steps

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def cancel(self):
        self.stroke = None
        self.ghost = {}

    def view(self):
        out = []
        for side, ghost in self.ghost.items():
            stroke = self.stroke if self.stroke is not None and self.stroke["side"] == side else None
            item = {"side": side, "center": ghost["tip"], "right": ghost["right"],
                    "up": ghost["up"], "kind": self.tools.shape, "sign": self.sign(),
                    "radius": self.sculpt.world_radius(), "state": "ready", "points": []}
            if stroke is not None:
                item.update({key: stroke[key] for key in ("right", "up", "kind", "sign", "radius")},
                            state="active", points=stroke["points"] + [ghost["tip"]])
            out.append(item)
        return {"shapes": out}
