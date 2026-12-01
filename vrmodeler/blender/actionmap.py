from ..core import actionspec as spec


def session_state(context):
    return context.window_manager.xr_session_state


def fill(amap):
    for action in spec.ACTIONS:
        item = amap.actionmap_items.new(action.name, True)
        item.type = action.kind
        for path in spec.USER_PATHS:
            item.user_paths.new(path)
        if action.kind == "POSE":
            item.pose_is_controller_grip = action.grip
            item.pose_is_controller_aim = action.aim
        if action.op:
            item.op = action.op
            item.op_mode = "PRESS"
        for key, paths in action.bindings.items():
            binding = item.bindings.new(key, True)
            binding.profile = spec.PROFILES[key]
            for path in paths:
                binding.component_paths.new(path)
            if action.kind == "FLOAT":
                binding.threshold = spec.THRESHOLD


def build(context):
    state = session_state(context)
    if state is None:
        return "no XR session state"
    amap = state.actionmaps.new(state, spec.ACTION_SET, True)
    fill(amap)
    if not state.action_set_create(context, amap):
        return "action set could not be created"
    for item in amap.actionmap_items:
        if not state.action_create(context, amap, item):
            return f"action {item.name} could not be created"
        for binding in item.bindings:
            if not state.action_binding_create(context, amap, item, binding):
                return f"binding {item.name}/{binding.name} could not be created"
    if not state.controller_pose_actions_set(context, spec.ACTION_SET, "grip_pose", "aim_pose"):
        return "controller poses could not be set"
    return ""


def activate(context):
    state = session_state(context)
    if state is None:
        return False
    return state.active_action_set_set(context, spec.ACTION_SET)
