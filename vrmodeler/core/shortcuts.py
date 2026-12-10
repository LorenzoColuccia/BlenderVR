from . import (
    boolean_actions,
    brush_distance,
    color_actions,
    file_actions,
    gizmo_state,
    lens,
    mirror_planes,
    multires_actions,
    placement,
    stabilizer,
    start_view,
)
from .files import SORTS
from .quickmode import HELD, INVERT, PANEL, SMOOTH
from .shortcut_tools import next_tool, shape_action

BUTTONS = ("a", "b", "stick_click")
INPUTS = (("right:a", "Right A"), ("right:b", "Right B"), ("left:a", "Left X"),
          ("left:b", "Left Y"), ("right:stick_click", "Right stick"), ("left:stick_click", "Left stick"))
ACTIONS = (("none", "Nothing"), ("undo", "Undo"), ("redo", "Redo"), ("home", "Reset view"), ("mode_object", "Object Mode"),
           ("mode_sculpt", "Sculpt Mode"),
           ("next_tool", "Next tool"), ("gizmo", "Transform gizmo"), ("delete", "Delete"), ("duplicate", "Duplicate"),
           ("flip_direction", "Brush direction"), ("mirror_x", "Mirror X"),
           ("shape_tool", "Clay tool"), ("shape_sign", "Add / Subtract"),
           ("shape_kind", "Sphere / Cube"), ("stabilizer", "Stabilizer"),
           ("lens", "Topology lens"), ("bool_add", "Bool +"), ("bool_sub", "Bool -"),
           (PANEL, "Menu (hold)"), (SMOOTH, "Smooth (hold)"), (INVERT, "Invert (hold)"),
           ("save", "Save"), ("save_version", "Save new version"), ("pick_color", "Pick color"),
           ("mres_up", "Multires level +"), ("mres_down", "Multires level -"))
SHAPE_ACTIONS = ("shape_tool", "shape_sign", "shape_kind")
DEFAULTS = {"right:a": "undo", "right:b": "redo", "left:a": INVERT, "left:b": PANEL,
            "right:stick_click": "gizmo", "left:stick_click": "home"}
HISTORY = ("undo", "redo")
OUTLINES = ("corners", "box", "off")
INPUT_KEYS = tuple(key for key, _ in INPUTS)
ACTION_KEYS = tuple(key for key, _ in ACTIONS)


class Preferences:
    def __init__(self, data=None, save=None):
        data = data if isinstance(data, dict) else {}
        stored = data.get("shortcuts") if isinstance(data.get("shortcuts"), dict) else {}
        valid = {k: v for k, v in stored.items() if k in INPUT_KEYS and v in ACTION_KEYS}
        self.shortcuts = {**DEFAULTS, **valid}
        if not data.get("gizmo_key") and valid.get("right:stick_click") == "home":
            self.shortcuts["right:stick_click"] = DEFAULTS["right:stick_click"]
        self.outline = data.get("outline") if data.get("outline") in OUTLINES else "corners"
        self.status = bool(data.get("status", False))
        self.hints = bool(data.get("hints", True))
        self.mirror_axes, self.mirror_halo = mirror_planes.stored(data)
        self.image_sort = data.get("image_sort") if data.get("image_sort") in SORTS else "name"
        self.placement = placement.clean(data.get("placement"))
        if not data.get("menu_hold"):
            self.placement["gaze"] = 0.0
        if not data.get("clay_keys") and self.shortcuts.get("left:a") == "undo":
            self.shortcuts["left:a"] = DEFAULTS["left:a"]
        self.start = start_view.clean(data.get("start_view"))
        self.stabilizer = stabilizer.clean(data.get("stabilizer"))
        self.brush_distance = brush_distance.clean(data.get("brush_distance"))
        self.lens = lens.clean(data.get("lens"))
        self.saver = save

    def to_dict(self):
        return {"shortcuts": dict(self.shortcuts), "outline": self.outline, "status": self.status, "hints": self.hints,
                "mirror_axes": self.mirror_axes, "mirror_halo": self.mirror_halo,
                "image_sort": self.image_sort, "placement": dict(self.placement), "start_view": dict(self.start),
                "stabilizer": self.stabilizer, "brush_distance": self.brush_distance,
                "lens": self.lens, "gizmo_key": True, "menu_hold": True, "clay_keys": True}

    def save(self):
        if self.saver is not None:
            self.saver(self.to_dict())

    def assign(self, key, action):
        if key in INPUT_KEYS and action in ACTION_KEYS:
            self.shortcuts[key] = action
            self.save()

    def reset(self):
        self.shortcuts = dict(DEFAULTS)
        self.save()

    def nudge(self, name, direction):
        placement.nudge(self.placement, name, direction)
        self.save()

    def nudge_start(self, name, direction):
        start_view.nudge(self.start, name, direction)
        self.save()

    def reset_placement(self):
        self.placement = placement.clean(None)
        self.save()


def change(session, action, label):
    scene, log = session.scene, session.undo_log
    mode = scene.current_mode()
    if mode == "EDIT":
        log.push("edit", 1 if scene.edit_op(action) else 0)
    elif mode == "OBJECT" and scene.object_op(action) and scene.undo_push(label):
        log.push("object", 1)


def execute(session, action, hand):
    scene = session.scene
    if action == "home":
        session.navigation.go_home(hand)
    elif action.startswith("mode_"):
        mode = action[len("mode_"):].upper()
        if scene.current_mode() != mode and (mode == "OBJECT" or scene.panel_state().get("can_edit")):
            session.undo_log.push("mode", int(bool(scene.set_mode(mode))))
            session.tool_state.sync(mode)
    elif action == "next_tool":
        next_tool(session.tool_state)
    elif action == "gizmo":
        session.navigation.pulse(hand, 0.3 if gizmo_state.toggle(scene, session.tool_state) else 0.05)
    elif action in SHAPE_ACTIONS:
        shape_action(session.tool_state, action)
    elif action in boolean_actions.SHORTCUTS:
        boolean_actions.run(scene, session.undo_log, session.tool_state,
                            boolean_actions.SHORTCUTS[action])
    elif action in ("delete", "duplicate"):
        change(session, action, action.title())
    elif action == "flip_direction":
        scene.flip_direction()
    elif action == "mirror_x":
        mirror = scene.panel_state().get("mirror")
        if mirror is not None:
            scene.set_mirror(0, not mirror[0])
    elif action == "stabilizer" and scene.current_mode() == "SCULPT":
        session.prefs.stabilizer = session.sculpt.toggle_stabilize()
        session.prefs.save()
    elif action == "pick_color":
        color_actions.pick(session)
    elif action in file_actions.SHORTCUTS:
        file_actions.shortcut(session, action)
    elif action in multires_actions.SHORTCUTS and scene.current_mode() == "SCULPT":
        multires_actions.shortcut(session, action)
    elif action == "lens" and scene.current_mode() == "SCULPT":
        session.prefs.lens = lens.next_size(session.prefs.lens)
        session.prefs.save()


class ShortcutTool:
    def __init__(self, prefs, run, on_history=None, on_hold=None):
        self.prefs = prefs
        self.run = run
        self.on_history = on_history
        self.on_hold = on_hold
        self.holding = {}
        self.capture = None
        self.assigned = None
        self.seen = 0

    def binding(self, hand, button):
        return self.prefs.shortcuts.get(f"{hand}:{button}", "none")

    def resolve(self, hand, button):
        if self.capture is not None:
            return None
        action = self.binding(hand, button)
        return action if action in HISTORY else None

    def update(self, frame, events):
        rest = []
        for event in events:
            if event.button not in BUTTONS or f"{event.hand}:{event.button}" not in INPUT_KEYS:
                rest.append(event)
                continue
            key = f"{event.hand}:{event.button}"
            if not event.pressed:
                if key in self.holding and self.on_hold is not None:
                    self.on_hold(key, self.holding.pop(key), False)
                continue
            if self.capture is not None:
                self.prefs.assign(key, self.capture)
                self.capture, self.assigned = None, key
                continue
            action = self.binding(event.hand, event.button)
            if action in HELD:
                self.holding[key] = action
                if self.on_hold is not None:
                    self.on_hold(key, action, True)
            elif action in HISTORY:
                self.seen += 1
                if self.on_history is not None:
                    self.on_history()
            elif action != "none":
                self.run(action, event.hand)
        return rest

    def cancel(self):
        self.capture = None
        self.holding.clear()

    def view(self):
        return {}
