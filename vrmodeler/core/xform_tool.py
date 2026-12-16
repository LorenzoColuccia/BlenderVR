from dataclasses import dataclass

from . import mathx, xform_math
from .commands import parents_first
from .holds import Hold, commit
from .inputs import POINTERS

POINTER = POINTERS[0]
GIZMO = 0.15
MARKERS = 8
CLOSE = 1e-5


@dataclass
class Drag:
    mode: str
    axis: tuple
    items: list
    pivot: tuple
    start: tuple
    start_rot: tuple


class XformTool:
    def __init__(self, scene, commands, tools, haptics=None, note=None):
        self.scene = scene
        self.commands = commands
        self.tools = tools
        self.haptics = haptics
        self.note = note
        self.drag = None
        self.pivot = None
        self.hand = None
        self.length = GIZMO
        self.done = 0

    def active(self):
        return self.tools.xform is not None and self.scene.current_mode() == "OBJECT"

    def update(self, frame, events):
        if not self.active():
            self.cancel()
            return events
        rest = []
        for event in events:
            if event.button != "trigger" or event.hand != POINTER:
                rest.append(event)
            elif event.pressed:
                self.begin(frame)
            else:
                self.finish()
        hand = frame.hand(POINTER)
        self.hand = hand.aim[0] if hand.active else None
        self.length = GIZMO * frame.scale()
        if self.drag is not None and hand.active:
            self.follow(hand)
        self.pivot = self.drag.pivot if self.drag else self.selection_center()
        return rest

    def selection_center(self):
        names = self.scene.selected()
        return xform_math.center([self.scene.get_pose(n)[0] for n in names]) if names else None

    def begin(self, frame):
        hand = frame.hand(POINTER)
        if self.drag is not None or not hand.active:
            return
        selection = self.scene.selected()
        name = self.scene.pick(hand.aim[0], mathx.pose_forward(hand.aim))
        if name is not None and name not in selection:
            self.commands.run("select.only", name=name)
            selection = [name]
        if not selection:
            self.tools.xform_note = "Select an object first"
            return self.pulse(0.1)
        if self.tools.xform == "origin":
            return self.put_origin(hand.aim[0], selection)
        items = [(n, self.scene.get_pose(n), self.scene.get_scale(n)) for n in selection]
        pivot = xform_math.center([pose[0] for _, pose, _ in items])
        self.drag = Drag(self.tools.xform, xform_math.axis_vector(self.tools.xform_axis), items,
                         pivot, hand.aim[0], hand.aim[1])
        self.tools.xform_note = None
        self.pulse(0.3)

    def put_origin(self, point, selection):
        done = self.scene.set_origins([(n, point) for n in selection])
        if done:
            self.scene.undo_push("VR Origin")
        self.tools.xform_note = None if done else "Only single-user meshes in Object Mode"
        self.pulse(0.2 if done else 0.05)

    def follow(self, hand):
        drag = self.drag
        if drag.mode == "move":
            offset = xform_math.move_offset(drag.start, hand.aim[0], drag.axis)
            found, label = xform_math.moved(drag.items, offset), xform_math.text("move", offset)
        elif drag.mode == "rotate":
            turn = xform_math.rotation_offset(drag.start_rot, hand.aim[1], drag.axis)
            found = xform_math.rotated(drag.items, drag.pivot, turn)
            label = xform_math.text("rotate", rotation=turn)
        else:
            factor = xform_math.scale_factor(drag.pivot, drag.start, hand.aim[0], drag.axis)
            found = xform_math.scaled(drag.items, drag.pivot, factor, drag.axis)
            label = xform_math.text("scale", factor=factor)
        for name, loc, rot, scale in parents_first(self.scene, found):
            self.scene.set_transform(name, loc, rot, scale)
        self.tools.xform_note = label

    def changed(self, drag):
        return any(not mathx.pose_close(self.scene.get_pose(n), pose, CLOSE)
                   or any(abs(a - b) > CLOSE for a, b in zip(self.scene.get_scale(n), scale))
                   for n, pose, scale in drag.items)

    def finish(self):
        drag, self.drag = self.drag, None
        if drag is None:
            return
        hold = Hold("trigger", [(n, None, pose, scale) for n, pose, scale in drag.items],
                    scaled=self.changed(drag) and drag.mode == "scale")
        done = commit(self.scene, self.commands, None, hold)
        self.done += 1 if done else 0
        self.pulse(0.2 if done else 0.05)
        if self.note is not None:
            self.note("xform", {"mode": drag.mode, "axis": self.tools.xform_axis, "done": done,
                                "count": len(drag.items)})

    def interrupt(self):
        if self.drag is None:
            return False
        self.cancel()
        return True

    def cancel(self):
        drag, self.drag = self.drag, None
        self.pivot = None
        self.hand = None
        if drag is not None:
            for name, pose, scale in parents_first(self.scene, drag.items):
                self.scene.set_transform(name, pose[0], pose[1], scale)

    def pulse(self, amplitude):
        if self.haptics is not None:
            self.haptics(POINTER, amplitude, 0.03)

    def origin_items(self):
        points = [self.scene.get_pose(n)[0] for n in self.scene.selected()[:MARKERS]]
        if self.hand is not None:
            points.append(self.hand)
        return [{"mode": "origin", "axis": "free", "pivot": point, "length": self.length * 0.4,
                 "hand": None, "active": False} for point in points]

    def view(self):
        if not self.active():
            return {"xforms": []}
        if self.tools.xform == "origin":
            return {"xforms": self.origin_items()}
        if self.pivot is None:
            return {"xforms": []}
        return {"xforms": [{"mode": self.tools.xform, "axis": self.tools.xform_axis,
                            "pivot": self.pivot, "length": self.length, "hand": self.hand,
                            "active": self.drag is not None}]}
