from . import (
    aim,
    frame_layout,
    mathx,
    menu_actions,
    menu_state,
    pages,
    panel,
    placement,
)
from .files import Browser
from .toolstate import ToolState
from .wrist import BallToggle, badge_pose

MENU_HAND = "left"
POINTER_HAND = "right"
MENU_BUTTON = "b"


def badge(menu, frame):
    if menu.scene.sculpt_target() is None and menu.scene.edit_target() is None:
        return None
    pose = badge_pose(frame.hand(MENU_HAND).grip[0], frame.head, frame.scale())
    return {"pose": pose, "text": pages.status(menu.state(False))}


class MenuTool:
    def __init__(self, scene, sculpt, log, haptics=None, fps=None, tools=None, note=None):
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
        self.front = False
        self.note = note
        self.noted = None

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
        shown = self.pose is not None and self.front
        if self.ball.update(hand, pointer, shown, frame.scale()):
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

    def state(self, detail=True):
        return menu_state.build(self, detail)

    def place(self, frame):
        prefs = self.shortcuts.prefs if self.shortcuts is not None else None
        values = prefs.placement if prefs is not None else placement.DEFAULTS
        if self.note is not None and values != self.noted:
            self.noted = dict(values)
            self.note("placement", dict(values))
        self.pose = placement.mount(frame.hand(MENU_HAND).grip, values, frame.scale())
        self.front = placement.front(
            self.front, placement.facing(self.pose, self.height, frame.head[0]))

    def aim(self, frame):
        hand = frame.hand(POINTER_HAND)
        point, plane = aim.cast(self.pose, hand) if self.front else (None, None)
        self.plane = plane
        on = plane is not None and panel.on_panel(self.height, plane)
        self.pointer = point if on or (point is not None and self.drag is not None) else None
        self.local = plane if on else None
        key = aim.pick(self.items, self.local, self.hover)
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
        self.front = False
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

    def covers(self, side):
        if self.pose is None:
            return False
        return side == MENU_HAND or (side == POINTER_HAND and self.pointer is not None)

    def voxel_view(self):
        grid = self.last_state.get("voxel_grid")
        if grid is None or "voxel" not in (self.hover, self.drag):
            return None
        return {"center": self.sculpt.anchor or grid["center"], "origin": grid["origin"],
                "cell": grid["cell"]}

    def view(self):
        if self.pose is None:
            return {"panel": None, "badge": self.badge, "ball": self.ball.at, "voxel": None}
        return {"badge": None, "ball": self.ball.at, "voxel": self.voxel_view(),
                "panel": {"pose": self.pose, "height": self.height,
                          "items": self.items, "regions": self.regions,
                          "hover": self.hover, "pointer": self.pointer,
                          "drag": self.drag, "back": not self.front}}
