from dataclasses import dataclass

from . import mathx
from .inputs import POINTERS
from .toolstate import EDIT_TOOLS

DRAG_TOOLS = ("move", "extrude", "inset", "bevel")
AMOUNT_TOOLS = ("inset", "bevel")
MIN_MOVE = 0.004
LABELS = {"move": "Move", "extrude": "Extrude Region", "inset": "Inset Faces",
          "bevel": "Bevel"}


@dataclass
class Drag:
    side: str
    tool: str
    start: tuple
    moved: bool = False


class EditTool:
    def __init__(self, scene, log, tools, haptics=None):
        self.scene = scene
        self.log = log
        self.tools = tools
        self.haptics = haptics
        self.hover = {}
        self.drag = None

    def active(self):
        return self.tools.tool in EDIT_TOOLS and self.scene.edit_target() is not None

    def update(self, frame, events):
        if not self.active():
            self.interrupt()
            self.hover.clear()
            return events
        for side in POINTERS:
            hand = frame.hand(side)
            busy = self.drag is not None and self.drag.side == side
            if hand.active and not busy:
                self.hover[side] = self.scene.edit_pick(hand.aim[0], mathx.pose_forward(hand.aim))
            elif not hand.active:
                self.hover.pop(side, None)
        rest = []
        for event in events:
            if event.button != "trigger":
                rest.append(event)
            elif event.pressed and self.drag is None:
                self.press(frame, event.hand)
            elif not event.pressed and self.drag is not None and self.drag.side == event.hand:
                self.release()
        if self.drag is not None:
            self.follow(frame)
        return rest

    def press(self, frame, side):
        element = self.hover.get(side)
        tool = self.tools.tool
        if tool == "select":
            if element is None:
                done = self.scene.edit_select_all("DESELECT")
            else:
                done = self.scene.edit_select(element, self.tools.extend)
            self.log.push("edit", 1 if done else 0)
            self.pulse(side, 0.2)
            return
        if element is None:
            return
        options = {"segments": self.tools.segments, "extend": self.tools.extend}
        if self.scene.edit_begin(tool, element, options):
            self.drag = Drag(side, tool, frame.hand(side).grip[0])
            self.hover.pop(side, None)
            self.pulse(side, 0.3)

    def follow(self, frame):
        drag = self.drag
        hand = frame.hand(drag.side)
        if not hand.active:
            return
        delta = mathx.sub(hand.grip[0], drag.start)
        distance = mathx.length(delta)
        if distance >= MIN_MOVE * frame.scale():
            drag.moved = True
        if not drag.moved:
            return
        if drag.tool in AMOUNT_TOOLS:
            self.scene.edit_update(distance)
        else:
            self.scene.edit_update(delta)

    def release(self):
        drag = self.drag
        self.drag = None
        if self.scene.edit_end(drag.moved, LABELS[drag.tool]):
            self.log.push("edit", 1)

    def interrupt(self):
        if self.drag is None:
            return False
        self.drag = None
        if self.scene.edit_end(False, "Cancel"):
            self.log.push("edit", 1)
        return True

    def pulse(self, side, amplitude):
        if self.haptics is not None:
            self.haptics(side, amplitude, 0.02)

    def cancel(self):
        self.interrupt()
        self.hover.clear()

    def view(self):
        hover = [dict(element, side=side) for side, element in self.hover.items()
                 if element is not None]
        return {"edit_hover": hover, "edit_drag": None if self.drag is None else self.drag.tool}
