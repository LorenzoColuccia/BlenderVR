from dataclasses import dataclass

from . import gizmo_math, mathx, xform_math
from .commands import parents_first
from .holds import Hold, commit
from .inputs import POINTERS

POINTER = POINTERS[0]
CLOSE = 1e-5
UP = (0.0, 1.0, 0.0)


@dataclass
class Grip:
    handle: tuple
    axis: tuple
    items: list
    pivot: tuple
    plane: tuple
    up: tuple
    anchor: object = None
    last: object = None
    target: object = None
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
    def __init__(self, scene, commands, tools, haptics=None, note=None, busy=None):
        self.scene = scene
        self.commands = commands
        self.tools = tools
        self.haptics = haptics
        self.note = note
        self.busy = busy or (lambda: False)
        self.drag = None
        self.hover = None
        self.pivot = None
        self.ray = None
        self.size = gizmo_math.LENGTH
        self.done = 0

    def active(self):
        return (self.tools.gizmo and self.scene.current_mode() == "OBJECT"
                and bool(self.scene.selected()))

    def owns_pointer(self):
        return self.hover is not None or self.drag is not None

    def update(self, frame, events):
        if not self.active():
            self.cancel()
            return events
        hand = frame.hand(POINTER)
        self.ray = (hand.aim[0], mathx.pose_forward(hand.aim)) if hand.active else None
        self.size = gizmo_math.LENGTH * frame.scale()
        if self.drag is None:
            self.pivot = xform_math.center([self.scene.get_pose(n)[0] for n in self.scene.selected()])
            self.look()
        rest = []
        for event in events:
            if event.button != "trigger" or event.hand != POINTER:
                rest.append(event)
            elif event.pressed:
                if not self.begin(hand):
                    rest.append(event)
            elif self.drag is not None:
                self.finish()
            else:
                rest.append(event)
        if self.drag is not None and self.ray is not None:
            self.follow()
        return rest

    def look(self):
        found = None
        if self.ray is not None and not self.busy():
            found = gizmo_math.pick(*self.ray, self.pivot, self.size)
        if found is not None and found != self.hover:
            self.pulse(0.1)
        self.hover = found

    def begin(self, hand):
        if self.drag is not None or self.hover is None or self.ray is None:
            return False
        items = [(n, self.scene.get_pose(n), self.scene.get_scale(n)) for n in self.scene.selected()]
        pivot = xform_math.center([pose[0] for _, pose, _ in items])
        direction = self.ray[1]
        up = gizmo_math.flat(mathx.q_rotate(hand.aim[1], UP), direction)
        up = mathx.normalize(up) if mathx.length(up) > gizmo_math.EPSILON else UP
        self.drag = Grip(self.hover, gizmo_math.axis_of(self.hover), items, pivot, direction, up)
        self.tools.xform_note = None
        self.pulse(0.3)
        return True

    def measure(self, drag):
        kind = drag.handle[0]
        if kind in ("move", "scale"):
            reach = gizmo_math.axis_param(*self.ray, drag.pivot, drag.axis)
            drag.target = None if reach is None else mathx.add(drag.pivot, mathx.mul(drag.axis, reach))
            return reach
        normal = drag.axis if kind == "rotate" else drag.plane
        hit = gizmo_math.plane_hit(*self.ray, drag.pivot, normal)
        drag.target = hit
        if kind == "rotate" and hit is not None and mathx.length(mathx.sub(hit, drag.pivot)) < (
                gizmo_math.MIN_ARM * gizmo_math.RING * self.size):
            return None
        return hit

    def follow(self):
        drag = self.drag
        value = self.measure(drag)
        if value is None:
            return
        kind = drag.handle[0]
        if drag.anchor is None:
            drag.anchor = drag.last = value
            return
        if kind == "move":
            offset = mathx.mul(drag.axis, value - drag.anchor)
            found, text = xform_math.moved(drag.items, offset), gizmo_math.label(drag.handle, offset)
        elif kind == "rotate":
            drag.angle += gizmo_math.signed_angle(drag.axis, mathx.sub(drag.last, drag.pivot),
                                                  mathx.sub(value, drag.pivot))
            drag.last = value
            found = xform_math.rotated(drag.items, drag.pivot, mathx.q_from_axis_angle(drag.axis, drag.angle))
            text = gizmo_math.label(drag.handle, angle=drag.angle)
        else:
            if kind == "scale":
                start = mathx.add(drag.pivot, mathx.mul(drag.axis, drag.anchor))
                factor = xform_math.scale_factor(drag.pivot, start, drag.target, drag.axis)
            else:
                growth = mathx.dot(mathx.sub(value, drag.anchor), drag.up) / self.size
                factor = max(xform_math.MIN_FACTOR, 1.0 + growth)
            found = xform_math.scaled(drag.items, drag.pivot, factor, drag.axis)
            text = gizmo_math.label(drag.handle, factor=factor)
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
        self.pivot = self.ray = self.hover = None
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
                            "drag": self.drag.handle if self.drag else None,
                            "hand": self.drag.target if self.drag else None,
                            "handles": gizmo_math.HANDLES, "colors": self.scene.axis_colors()}]}
