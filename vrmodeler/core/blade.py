from . import mathx, sheet
from .inputs import POINTERS
from .toolstate import LINE_TOOLS, ToolState

LENGTH = 1.6
HALF_HEIGHT = 0.4
BEHIND = 0.4
ALONG = 20
ALPHA = {"ready": 0.2, "armed": 0.34}
UP = (0.0, 1.0, 0.0)
SIDE = (1.0, 0.0, 0.0)


def blade(hand, scale):
    forward = mathx.pose_forward(hand.aim)
    up = mathx.q_rotate(hand.aim[1], UP)
    normal = mathx.q_rotate(hand.aim[1], SIDE)
    return {"origin": hand.aim[0], "forward": forward, "up": up, "normal": normal,
            "length": LENGTH * scale, "half_height": HALF_HEIGHT * scale, "scale": scale}


def plane(shape):
    normal = shape["normal"]
    return (*normal, mathx.dot(normal, shape["origin"]))


def reach(distance):
    if distance < 0.0:
        return sheet.fade(-distance / BEHIND, 0.0)
    return sheet.fade(distance)


def sheet_of(shape):
    length = shape["length"]
    steps = [-BEHIND + (1.0 + BEHIND) * i / ALONG for i in range(ALONG + 1)]
    points = [mathx.add(shape["origin"], mathx.mul(shape["forward"], length * s)) for s in steps]
    weights = [reach(s) for s in steps]
    return sheet.ribbon(points, shape["up"], shape["half_height"], weights)


class BladeTool:
    def __init__(self, scene, log, tools=None, haptics=None, note=None):
        self.scene = scene
        self.log = log
        self.tools = tools or ToolState()
        self.haptics = haptics
        self.note = note
        self.armed = set()
        self.blades = {}
        self.cuts = 0
        self.failed = 0

    def active(self):
        return self.tools.tool in LINE_TOOLS and self.scene.sculpt_target() is not None

    def update(self, frame, events):
        if not self.active():
            self.armed.clear()
            self.blades = {}
            return events
        rest = []
        for event in events:
            if event.button != "trigger":
                rest.append(event)
            elif event.pressed:
                self.armed.add(event.hand)
                self.pulse(event.hand, 0.2)
            elif event.hand in self.armed:
                self.armed.discard(event.hand)
                self.cut(frame, event.hand)
        self.blades = {side: blade(frame.hand(side), frame.scale())
                       for side in POINTERS if frame.hand(side).active}
        return rest

    def cut(self, frame, side):
        hand = frame.hand(side)
        if not hand.active:
            return
        shape = blade(hand, frame.scale())
        ok = self.scene.line_gesture(self.tools.tool, shape["origin"], shape["forward"],
                                     shape["up"])
        if ok:
            self.cuts += 1
            self.log.push("line", 1)
            self.pulse(side, 0.6)
        else:
            self.failed += 1
        if self.note is not None:
            self.note("line", {"tool": self.tools.tool, "hand": side, "ok": ok})

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.03)

    def cancel(self):
        self.armed.clear()
        self.blades = {}

    def view(self):
        out = []
        for side, shape in self.blades.items():
            out.append(dict(shape, side=side, state="armed" if side in self.armed else "ready"))
        return {"blades": out}
