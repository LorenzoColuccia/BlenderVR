from dataclasses import dataclass, field

ACTION_SET = "vrmodeler"
LEFT = "/user/hand/left"
RIGHT = "/user/hand/right"
USER_PATHS = (LEFT, RIGHT)
THRESHOLD = 0.3

PROFILES = {
    "index": "/interaction_profiles/valve/index_controller",
    "touch": "/interaction_profiles/oculus/touch_controller",
    "vive": "/interaction_profiles/htc/vive_controller",
}

HAND_FIELDS = ("trigger", "squeeze", "a", "b", "stick_click", "stick_x", "stick_y")


@dataclass(frozen=True)
class Action:
    name: str
    kind: str
    grip: bool = False
    aim: bool = False
    bindings: dict = field(default_factory=dict)
    op: str = ""


def _both(path, *profiles):
    return {p: (path, path) for p in profiles}


ALL = tuple(PROFILES)

ACTIONS = (
    Action("grip_pose", "POSE", grip=True, bindings=_both("/input/grip/pose", *ALL)),
    Action("aim_pose", "POSE", aim=True, bindings=_both("/input/aim/pose", *ALL)),
    Action("trigger", "FLOAT", bindings=_both("/input/trigger/value", *ALL)),
    Action("squeeze", "FLOAT", bindings={
        **_both("/input/squeeze/value", "index", "touch"),
        **_both("/input/squeeze/click", "vive"),
    }),
    Action("a", "FLOAT", op="vrmodeler.shortcut", bindings={
        **_both("/input/a/click", "index"),
        "touch": ("/input/x/click", "/input/a/click"),
    }),
    Action("b", "FLOAT", op="vrmodeler.shortcut", bindings={
        **_both("/input/b/click", "index"),
        "touch": ("/input/y/click", "/input/b/click"),
        **_both("/input/menu/click", "vive"),
    }),
    Action("stick_click", "FLOAT", op="vrmodeler.shortcut", bindings={
        **_both("/input/thumbstick/click", "index", "touch"),
        **_both("/input/trackpad/click", "vive"),
    }),
    Action("stick_x", "FLOAT", bindings={
        **_both("/input/thumbstick/x", "index", "touch"),
        **_both("/input/trackpad/x", "vive"),
    }),
    Action("stick_y", "FLOAT", bindings={
        **_both("/input/thumbstick/y", "index", "touch"),
        **_both("/input/trackpad/y", "vive"),
    }),
    Action("haptic", "VIBRATION", bindings=_both("/output/haptic", *ALL)),
)


def float_actions():
    return [a.name for a in ACTIONS if a.kind == "FLOAT"]


def problems():
    found = []
    names = [a.name for a in ACTIONS]
    if len(set(names)) != len(names):
        found.append("duplicate action names")
    if sum(a.grip for a in ACTIONS) != 1 or sum(a.aim for a in ACTIONS) != 1:
        found.append("exactly one grip and one aim pose action are required")
    if sorted(float_actions()) != sorted(HAND_FIELDS):
        found.append("float actions must match HAND_FIELDS")
    for action in ACTIONS:
        if not action.bindings:
            found.append(f"{action.name}: no bindings")
        if action.op and action.kind != "FLOAT":
            found.append(f"{action.name}: only float actions can call operators")
        for profile, paths in action.bindings.items():
            where = f"{action.name}/{profile}"
            if profile not in PROFILES:
                found.append(f"{where}: unknown profile")
            if len(paths) != len(USER_PATHS):
                found.append(f"{where}: needs one component path per hand")
            for path in paths:
                prefix = "/output/" if action.kind == "VIBRATION" else "/input/"
                if not path.startswith(prefix):
                    found.append(f"{where}: {path} must start with {prefix}")
                if action.kind == "POSE" and not path.endswith("/pose"):
                    found.append(f"{where}: {path} is not a pose")
                if action.kind == "FLOAT" and path.endswith("/pose"):
                    found.append(f"{where}: {path} is a pose")
    return found
