from dataclasses import dataclass

from . import gizmo_math, mathx, xform_math
from .commands import parents_first
from .holds import Hold, commit
from .inputs import POINTERS

POINTER = POINTERS[0]
CLOSE = 1e-5


@dataclass
class Grip:
    handle: tuple
    axis: tuple
    items: list
    pivot: tuple
    start: tuple
    last: tuple
    angle: float = 0.0


def toggle(scene, tools):
    if scene.current_mode() != "OBJECT":
        return False
    tools.gizmo = not tools.gizmo
    tools.xform_note = None
    if tools.gizmo:
        tools.xform = tools.place = None
        tools.xform_note = None if scene.selected() else "Select an object first"
    return True


class GizmoTool:
    def __init__(self, scene, commands, tools, haptics=None, note=None):
        self.scene = scene
        self.commands = commands
        self.tools = tools
        self.haptics = haptics
        self.note = note
        self.drag = None
        self.hover = None
        self.pivot = None
        self.hand = None
        self.size = gizmo_math.LENGTH
        self.done = 0

    def active(self):
        return (self.tools.gizmo and self.scene.current_mode() == "OBJECT"
                and bool(self.scene.selected()))

    def update(self, frame, events):
        if not self.active():
            self.cancel()
            return events
        hand = frame.hand(POINTER)
        self.hand = hand.aim[0] if hand.active else None
        self.size = gizmo_math.LENGTH * frame.scale()
        if self.drag is None:
            self.pivot = xform_math.center([self.scene.get_pose(n)[0] for n in self.scene.selected()])
            self.look(self.hand)
        rest = []
        for event in events:
            if event.button != "trigger" or event.hand != POINTER:
                rest.append(event)
            elif event.pressed:
                if not self.begin(frame):
                    rest.append(event)
            elif self.drag is not None:
                self.finish()
            else:
                rest.append(event)
        if self.drag is not None and hand.active:
            self.follow(hand.aim[0])
        return rest

    def look(self, point):
        found = None if point is None else gizmo_math.pick(point, self.pivot, self.size)
        if found is not None and found != self.hover:
            self.pulse(0.1)
        self.hover = found

    def begin(self, frame):
        hand = frame.hand(POINTER)
        if self.drag is not None or self.hover is None or not hand.active:
            return False
        items = [(n, self.scene.get_pose(n), self.scene.get_scale(n)) for n in self.scene.selected()]
        pivot = xform_math.center([pose[0] for _, pose, _ in items])
        self.drag = Grip(self.hover, gizmo_math.axis_of(self.hover), items, pivot, hand.aim[0], hand.aim[0])
        self.tools.xform_note = None
        self.pulse(0.3)
        return True

    def follow(self, point):
        drag = self.drag
        kind = drag.handle[0]
        if kind == "move":
            offset = xform_math.move_offset(drag.start, point, drag.axis)
            found, text = xform_math.moved(drag.items, offset), gizmo_math.label(drag.handle, offset)
        elif kind == "rotate":
            drag.angle += gizmo_math.signed_angle(drag.axis, mathx.sub(drag.last, drag.pivot),
                                                  mathx.sub(point, drag.pivot))
            found = xform_math.rotated(drag.items, drag.pivot, mathx.q_from_axis_angle(drag.axis, drag.angle))
            text = gizmo_math.label(drag.handle, angle=drag.angle)
        else:
            factor = xform_math.scale_factor(drag.pivot, drag.start, point, drag.axis)
            found, text = xform_math.scaled(drag.items, drag.pivot, factor, drag.axis), gizmo_math.label(
                drag.handle, factor=factor)
        drag.last = point
        for name, loc, rot, scale in parents_first(self.scene, found):
            self.scene.set_transform(name, loc, rot, scale)
        self.tools.xform_note = text

    def changed(self, drag):
        return any(not mathx.pose_close(self.scene.get_pose(n), pose, CLOSE)
                   or any(abs(a - b) > CLOSE for a, b in zip(self.scene.get_scale(n), scale))
                   for n, pose, scale in drag.items)

    def finish(self):
        drag, self.drag = self.drag, None
        hold = Hold("trigger", [(n, None, pose, scale) for n, pose, scale in drag.items],
                    scaled=self.changed(drag) and drag.handle[0] in ("scale", "uniform"))
        done = commit(self.scene, self.commands, None, hold)
        self.done += 1 if done else 0
        self.pulse(0.2 if done else 0.05)
        if self.note is not None:
            self.note("gizmo", {"handle": list(drag.handle), "done": done, "count": len(drag.items)})

    def interrupt(self):
        if self.drag is None:
            return False
        self.cancel()
        return True

    def cancel(self):
        drag, self.drag = self.drag, None
        self.pivot = self.hand = self.hover = None
        if drag is not None:
            for name, pose, scale in parents_first(self.scene, drag.items):
                self.scene.set_transform(name, pose[0], pose[1], scale)

    def pulse(self, amplitude):
        if self.haptics is not None:
            self.haptics(POINTER, amplitude, 0.03)

    def view(self):
        if self.pivot is None or not self.active():
            return {"gizmos": []}
        return {"gizmos": [{"pivot": self.pivot, "size": self.size, "hover": self.hover,
                            "drag": self.drag.handle if self.drag else None, "hand": self.hand,
                            "handles": gizmo_math.HANDLES, "colors": self.scene.axis_colors()}]}
