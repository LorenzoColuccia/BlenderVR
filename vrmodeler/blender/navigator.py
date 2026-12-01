import bpy

from ..core import mathx


class XrNavigator:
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
