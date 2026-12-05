import bpy

from ..core import mathx

BASE = ("base_pose_type", "base_pose_location", "base_pose_angle", "base_scale")


class XrNavigator:
    def __init__(self):
        self.saved = None

    def set_base(self, location, angle):
        settings = bpy.context.window_manager.xr_session_settings
        if self.saved is None:
            self.saved = {name: getattr(settings, name) for name in BASE}
            self.saved["base_pose_location"] = tuple(settings.base_pose_location)
        settings.base_pose_type = "CUSTOM"
        settings.base_pose_location = location
        settings.base_pose_angle = angle
        settings.base_scale = 1.0

    def restore(self):
        if self.saved is None:
            return
        settings = bpy.context.window_manager.xr_session_settings
        for name, value in self.saved.items():
            setattr(settings, name, value)
        self.saved = None

    def state(self):
        context = bpy.context
        if not bpy.types.XrSessionState.is_running(context):
            return None
        return context.window_manager.xr_session_state

    def get(self):
        state = self.state()
        if state is None:
            return None
        rot = tuple(state.navigation_rotation)
        if not any(rot):
            rot = mathx.IDENTITY_Q
        return (tuple(state.navigation_location), rot, float(state.navigation_scale))

    def set(self, sim):
        state = self.state()
        if state is None:
            return
        state.navigation_location = sim[0]
        state.navigation_rotation = mathx.q_normalize(sim[1])
        state.navigation_scale = sim[2]

    def limits(self):
        settings = bpy.context.window_manager.xr_session_settings
        return (settings.clip_start, settings.clip_end)
