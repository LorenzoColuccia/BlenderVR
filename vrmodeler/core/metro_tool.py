from . import mathx, metro_spec, wrist
from .inputs import POINTERS
from .sculpt import ray_point
from .toolstate import METRO, ToolState


class MetroTool:
    def __init__(self, scene, tools=None, haptics=None, note=None):
        self.scene = scene
        self.tools = tools or ToolState()
        self.haptics = haptics
        self.note = note
        self.stroke = None
        self.tips = {}
        self.head = mathx.IDENTITY_POSE
        self.scale = 1.0
        self.measured = 0
        self.dropped = 0

    def active(self):
        return self.tools.tool == METRO and self.scene.sculpt_target() is not None

    def update(self, frame, events):
        self.head, self.scale = frame.head, frame.scale()
        if not self.active():
            self.cancel()
            return events
        self.aim(frame)
        rest = []
        for event in events:
            if event.button != "trigger":
                rest.append(event)
            elif event.pressed and self.stroke is None and event.hand in self.tips:
                self.begin(event.hand)
            elif not event.pressed and self.stroke is not None and self.stroke["side"] == event.hand:
                self.finish()
        self.follow()
        return rest

    def aim(self, frame):
        self.tips = {}
        for side in POINTERS:
            hand = frame.hand(side)
            if not hand.active:
                continue
            hit = self.scene.sculpt_hit(hand.aim[0], mathx.pose_forward(hand.aim))
            if hit is None:
                self.tips[side] = (ray_point(hand, metro_spec.FREE_REACH * self.scale), "free")
            else:
                self.tips[side] = (ray_point(hand, hit[0]), "surface")
        if self.stroke is not None and self.stroke["side"] not in self.tips:
            self.stroke = None

    def begin(self, side):
        point = self.tips[side][0]
        self.stroke = {"side": side, "a": point, "b": point}
        self.pulse(side, 0.2)

    def follow(self):
        if self.stroke is not None:
            self.stroke["b"] = self.tips[self.stroke["side"]][0]

    def finish(self):
        stroke, self.stroke = self.stroke, None
        length = mathx.distance(stroke["a"], stroke["b"])
        if length < metro_spec.MIN_LENGTH * self.scale:
            self.dropped += 1
            self.pulse(stroke["side"], 0.1)
            return
        rulers = self.tools.rulers
        rulers.append({"a": stroke["a"], "b": stroke["b"]})
        del rulers[:-metro_spec.MAX_RULERS]
        self.measured += 1
        self.pulse(stroke["side"], 0.4)
        if self.note is not None:
            self.note("metro", {"length_cm": round(length * 100.0, 2)})

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def cancel(self):
        self.stroke = None
        self.tips = {}

    def tag(self, item, state):
        a, b = item["a"], item["b"]
        middle = mathx.lerp(a, b, 0.5)
        return ({"a": a, "b": b, "state": state, "scale": self.scale},
                {"pose": wrist.badge_pose(middle, self.head, self.scale),
                 "text": metro_spec.length_text(mathx.distance(a, b))})

    def view(self):
        if self.tools.mode != "SCULPT":
            return {"rulers": [], "tags": [], "tips": []}
        found = [self.tag(item, "done") for item in self.tools.rulers]
        if self.stroke is not None:
            found.append(self.tag(self.stroke, "live"))
        tips = [{"point": point, "state": state, "scale": self.scale}
                for side, (point, state) in self.tips.items()
                if self.stroke is None or self.stroke["side"] != side]
        return {"rulers": [ruler for ruler, _ in found], "tags": [tag for _, tag in found],
                "tips": tips}
