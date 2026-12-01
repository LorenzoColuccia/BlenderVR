from . import mathx, panel
from .toolstate import BRUSH, ToolState
from .wrist import anchored, billboard, facing

MENU_HAND = "left"
POINTER_HAND = "right"
MENU_BUTTON = "b"
SHOW_FACING = 0.7
HIDE_FACING = 0.45
BADGE_LIFT = 0.06
SQUEEZE_BLOCK = 0.5


class MenuTool:
    def __init__(self, scene, sculpt, log, haptics=None, fps=None, tools=None):
        self.scene = scene
        self.tools = tools or ToolState()
        self.sculpt = sculpt
        self.log = log
        self.haptics = haptics
        self.fps = fps or (lambda: 0.0)
        self.pinned = False
        self.gesture = False
        self.pose = None
        self.items = []
        self.height = 0.0
        self.local = None
        self.pointer = None
        self.hover = None
        self.drag = None
        self.capture = False
        self.plane = None
        self.badge = None

    def update(self, frame, events):
        rest = []
        for event in events:
            if event.hand == MENU_HAND and event.button == MENU_BUTTON:
                if event.pressed:
                    self.pinned = not self.pinned
                continue
            rest.append(event)
        hand = frame.hand(MENU_HAND)
        self.gesture = self.wrist_turned(hand, frame.head)
        if not hand.active or not (self.pinned or self.gesture):
            self.close()
            self.badge = self.make_badge(frame) if hand.active else None
            return rest
        self.badge = None
        self.items, self.height = panel.layout(self.state())
        self.place(frame)
        self.aim(frame)
        out = []
        for event in rest:
            if event.hand == POINTER_HAND and event.button == "trigger":
                if event.pressed and self.local is not None:
                    self.press()
                    continue
                if not event.pressed and self.capture:
                    self.capture = False
                    self.drag = None
                    continue
            out.append(event)
        if self.drag is not None and self.plane is not None:
            self.slide()
        return out

    def wrist_turned(self, hand, head):
        if not hand.active or hand.squeeze >= SQUEEZE_BLOCK:
            return False
        return facing(hand, head) > (HIDE_FACING if self.gesture else SHOW_FACING)

    def state(self):
        state = dict(self.scene.panel_state())
        state.update(radius=self.sculpt.radius, fps=self.fps(), tool=self.tools.tool,
                     expanded=self.tools.expanded, tab=self.tools.tab)
        if state.get("mode") == "SCULPT":
            state["catalog"] = self.scene.brush_catalog()
        return state

    def place(self, frame):
        self.pose = anchored(frame.hand(MENU_HAND).grip, self.height, frame.scale())

    def aim(self, frame):
        origin, rot, scale = self.pose
        hand = frame.hand(POINTER_HAND)
        found = None
        self.plane = None
        if hand.active:
            start = hand.aim[0]
            direction = mathx.pose_forward(hand.aim)
            normal = mathx.q_rotate(rot, (0.0, 0.0, 1.0))
            denom = mathx.dot(direction, normal)
            if abs(denom) > 1e-6:
                t = mathx.dot(mathx.sub(origin, start), normal) / denom
                point = mathx.add(start, mathx.mul(direction, t))
                local = mathx.mul(mathx.q_rotate(mathx.q_conj(rot), mathx.sub(point, origin)),
                                  1.0 / scale)
                if t > 0.0:
                    self.plane = local
                if t > 0.0 and (self.drag is not None or panel.on_panel(self.height, local)):
                    found = (point, local)
        self.pointer, self.local = found if found else (None, None)
        if self.local is not None and not panel.on_panel(self.height, self.local):
            self.local = None
        item = None if self.local is None else panel.hit(self.items, self.local)
        key = item.key if item is not None and item.enabled else None
        if key is not None and key != self.hover:
            self.pulse(0.08)
        self.hover = key

    def make_badge(self, frame):
        if self.scene.sculpt_target() is None:
            return None
        state = self.state()
        text = "{}  |  {:.1f} cm  |  {:.0f} fps".format(state.get("brush") or "-",
                                                     state["radius"] * 100.0, state["fps"])
        anchor = frame.hand(MENU_HAND).grip[0]
        rot = billboard(anchor, frame.head)
        lift = mathx.mul(mathx.q_rotate(rot, (0.0, 1.0, 0.0)), BADGE_LIFT * frame.scale())
        return {"pose": (mathx.add(anchor, lift), rot, frame.scale()), "text": text}

    def find(self, key):
        return next((item for item in self.items if item.key == key), None)

    def press(self):
        self.capture = True
        item = self.find(self.hover) if self.hover else None
        if item is None:
            return
        self.pulse(0.3)
        if item.kind == "slider":
            self.drag = item.key
            self.slide()
        else:
            self.act(item)

    def act(self, item):
        kind, _, name = item.key.partition(":")
        if kind == "brush":
            self.scene.set_brush(name)
            self.tools.choose(BRUSH)
        elif kind == "tool":
            self.tools.choose(name)
        elif kind == "tab":
            self.tools.tab = name
        elif kind == "expand":
            self.tools.expanded = not self.tools.expanded
        elif item.key == "direction":
            self.scene.flip_direction()
        elif item.key.startswith("mirror:"):
            self.scene.set_mirror(panel.AXES.index(item.key[-1]), not item.on)
        elif item.key == "mode":
            target = "OBJECT" if self.scene.panel_state().get("mode") == "SCULPT" else "SCULPT"
            self.scene.set_mode(target)

    def slide(self):
        item = self.find(self.drag)
        if item is None:
            return
        unit = panel.slider_unit(item, self.plane[0])
        if item.key == "radius":
            self.sculpt.radius = panel.unit_radius(unit)
        elif item.key == "strength":
            self.scene.set_strength(unit)

    def close(self):
        self.pose = None
        self.items = []
        self.local = None
        self.plane = None
        self.pointer = None
        self.hover = None
        self.drag = None
        self.capture = False

    def pulse(self, amplitude):
        if self.haptics is not None:
            self.haptics(POINTER_HAND, amplitude, 0.02)

    def cancel(self):
        self.pinned = False
        self.badge = None
        self.close()

    def view(self):
        if self.pose is None:
            return {"panel": None, "badge": self.badge}
        return {"badge": None, "panel": {"pose": self.pose, "height": self.height, "items": self.items,
                          "hover": self.hover, "pointer": self.pointer, "drag": self.drag}}
