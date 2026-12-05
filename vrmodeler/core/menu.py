from . import frame_layout, mathx, menu_actions, pages, panel, settings_actions
from .files import Browser
from .toolstate import MODE_TABS, ToolState
from .wrist import BallToggle, badge_pose, beside

MENU_HAND = "left"
POINTER_HAND = "right"
MENU_BUTTON = "b"


def badge(menu, frame):
    if menu.scene.sculpt_target() is None and menu.scene.edit_target() is None:
        return None
    pose = badge_pose(frame.hand(MENU_HAND).grip[0], frame.head, frame.scale())
    return {"pose": pose, "text": pages.status(menu.state())}


class MenuTool:
    def __init__(self, scene, sculpt, log, haptics=None, fps=None, tools=None):
        self.scene = scene
        self.tools = tools or ToolState()
        self.sculpt = sculpt
        self.log = log
        self.haptics = haptics
        self.fps = fps or (lambda: 0.0)
        self.pinned = False
        self.ball = BallToggle()
        self.show_status = False
        self.shortcuts = None
        self.pose = None
        self.items = []
        self.regions = ()
        self.height = 0.0
        self.last_state = {}
        self.head = ((0.0, 0.0, 0.0), mathx.IDENTITY_Q)
        self.scale = 1.0
        self.slide_start = None
        self.files = None
        self.local = self.pointer = self.hover = self.drag = self.plane = self.badge = None
        self.capture = False

    def update(self, frame, events):
        self.head = frame.head
        self.scale = frame.scale()
        hand = frame.hand(MENU_HAND)
        pointer = frame.hand(POINTER_HAND)
        rest = []
        for event in events:
            if event.hand == MENU_HAND and event.button == MENU_BUTTON:
                if event.pressed:
                    self.toggle_pin()
                continue
            rest.append(event)
        if self.pose is not None:
            self.aim(frame)
        if self.ball.update(hand, pointer, self.pointer if self.local else None, frame.scale()):
            self.pulse(0.15)
        rest, pressed = self.ball.take(rest, POINTER_HAND)
        if pressed:
            self.toggle_pin()
            self.pulse(0.4)
        if not hand.active or not self.pinned:
            self.close()
            self.badge = badge(self, frame) if hand.active and self.show_status else None
            return rest
        self.badge = None
        self.last_state = self.state()
        built = frame_layout.layout(self.last_state)
        self.items, self.regions, self.height = built.items, built.regions, built.height
        self.place(frame)
        self.aim(frame)
        out = []
        for event in rest:
            if event.hand == POINTER_HAND and event.button == "trigger":
                if event.pressed and self.local is not None:
                    self.press()
                    continue
                if not event.pressed and self.capture:
                    self.release()
                    continue
            out.append(event)
        if self.drag is not None and self.plane is not None:
            self.slide()
        return out

    def toggle_pin(self):
        self.pinned = not self.pinned


    def browser(self):
        if self.files is None:
            sort = self.shortcuts.prefs.image_sort if self.shortcuts is not None else "name"
            self.files = Browser(self.scene.image_folder(), sort=sort)
        return self.files

    def state(self):
        state = dict(self.scene.panel_state())
        mode = self.tools.sync(state.get("mode"))
        tools = self.tools
        state.update(mode=mode, radius=self.sculpt.radius, fps=self.fps(), tool=tools.tool,
                     expanded=tools.expanded, cat=tools.tab, page=tools.current_page(),
                     tabs=MODE_TABS[mode], extend=tools.extend, segments=tools.segments,
                     adding=tools.adding, open_mod=tools.open_mod, note=tools.note)
        if mode == "SCULPT" and state["page"] == "Brushes":
            state["catalog"] = self.scene.brush_catalog()
        if state["page"] == "Settings" and self.shortcuts is not None:
            state["settings"] = settings_actions.state(self)
        if state["page"] == "Images":
            state["files"] = self.browser().view()
        if state["page"] == "Modifiers" and state.get("can_edit"):
            state["modifiers"] = self.scene.modifier_state()
        state["status"] = pages.status(state)
        return state

    def place(self, frame):
        self.pose = beside(frame.hand(MENU_HAND).grip, frame.head, self.height, panel.WIDTH,
                           frame.scale())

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
            self.slide_start = menu_actions.begin_slide(self, item.key)
            self.slide()
        else:
            menu_actions.act(self, item)

    def slide(self):
        item = self.find(self.drag)
        if item is not None:
            menu_actions.slide(self, item.key, panel.slider_unit(item, self.plane[0]))

    def release(self):
        self.capture = False
        if self.drag is not None:
            menu_actions.end_slide(self, self.slide_start)
        self.drag = None
        self.slide_start = None

    def close(self):
        if self.drag is not None:
            menu_actions.end_slide(self, self.slide_start)
        self.slide_start = self.pose = self.local = self.plane = None
        self.pointer = self.hover = self.drag = None
        self.items = []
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
            return {"panel": None, "badge": self.badge, "ball": self.ball.at}
        return {"badge": None, "ball": self.ball.at, "panel": {"pose": self.pose, "height": self.height,
                                         "items": self.items, "regions": self.regions,
                                         "hover": self.hover, "pointer": self.pointer,
                                         "drag": self.drag}}
