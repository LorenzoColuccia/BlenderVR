from . import knife, knife_lines, mathx, shape_path
from .inputs import POINTERS
from .sculpt import ray_point
from .toolstate import KNIFE, ToolState

REACH = 0.3
END_FRACTION = 0.2
FORWARD = (0.0, 0.0, -1.0)
RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)


class KnifeTool:
    def __init__(self, scene, log, tools=None, haptics=None, note=None):
        self.scene = scene
        self.log = log
        self.tools = tools or ToolState()
        self.haptics = haptics
        self.note = note
        self.stroke = None
        self.ghost = {}
        self.scale = 1.0
        self.cuts = 0
        self.failed = 0

    def active(self):
        return self.tools.tool == KNIFE and self.scene.sculpt_target() is not None

    def update(self, frame, events):
        if not self.active():
            self.cancel()
            return events
        self.scale = frame.scale()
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
                rotation = hand.aim[1]
                self.ghost[side] = {"tip": ray_point(hand, REACH * self.scale),
                                    "forward": mathx.pose_forward(hand.aim),
                                    "right": mathx.q_rotate(rotation, RIGHT),
                                    "up": mathx.q_rotate(rotation, UP)}
        if self.stroke is not None and self.stroke["side"] not in self.ghost:
            self.stroke = None

    def begin(self, side):
        ghost = self.ghost[side]
        self.stroke = {"side": side, "points": [ghost["tip"]], "forward": ghost["forward"],
                       "spacing": knife.SPACING * self.scale}
        self.pulse(side, 0.2)

    def follow(self):
        stroke = self.stroke
        if stroke is None:
            return
        ghost = self.ghost[stroke["side"]]
        points = stroke["points"]
        if mathx.distance(ghost["tip"], points[-1]) >= stroke["spacing"]:
            points.append(ghost["tip"])
            stroke["forward"] = mathx.add(stroke["forward"], ghost["forward"])
        if len(points) > shape_path.MAX_POINTS:
            stroke["points"] = points[::2] + ([points[-1]] if len(points) % 2 == 0 else [])
            stroke["spacing"] *= 2.0

    def hint(self):
        direction = mathx.normalize(self.stroke["forward"])
        return direction if mathx.length(direction) > 0.0 else FORWARD

    def finish(self):
        stroke, self.stroke = self.stroke, None
        points = stroke["points"]
        tip = self.ghost[stroke["side"]]["tip"]
        if mathx.distance(tip, points[-1]) > END_FRACTION * stroke["spacing"]:
            points.append(tip)
        hint = mathx.normalize(stroke["forward"])
        hint = hint if mathx.length(hint) > 0.0 else FORWARD
        if knife.length_of(points) < knife.MIN_LENGTH * self.scale:
            done, text, steps = False, "Draw a longer curve", 0
        else:
            done, text, steps = self.scene.knife_cut(points, hint, self.scale)
        self.log.push("knife", steps)
        self.tools.note = text
        self.cuts += 1 if done else 0
        self.failed += 0 if done else 1
        self.pulse(stroke["side"], 0.6 if done else 0.1)
        if self.note is not None:
            self.note("knife", {"points": len(points), "done": bool(done)})

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def cancel(self):
        self.stroke = None
        self.ghost = {}

    def view(self):
        out = []
        for side, ghost in self.ghost.items():
            item = {"side": side, "tip": ghost["tip"], "right": ghost["right"], "up": ghost["up"],
                    "state": "ready", "path": [], "normal": ghost["forward"], "closed": False,
                    "scale": self.scale}
            stroke = self.stroke if self.stroke is not None and self.stroke["side"] == side else None
            if stroke is not None:
                found = knife_lines.beam(stroke["points"] + [ghost["tip"]], self.hint(), self.scale)
                item["state"] = "active"
                if found is not None:
                    item.update(found)
            out.append(item)
        return {"knives": out}
