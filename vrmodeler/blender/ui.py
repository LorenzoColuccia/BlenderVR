import os

import bpy
from bpy.props import BoolProperty, FloatProperty

from . import paths, runtime


class VRMODELER_Preferences(bpy.types.AddonPreferences):
    bl_idname = paths.ROOT

    record_sessions: BoolProperty(
        name="Record Sessions",
        description="Save controller input, timings and errors of each VR or simulator session",
        default=True,
    )
    grab_boost: FloatProperty(
        name="Grab Boost",
        description="Extra world movement for fast pulls with one hand (0 = always 1:1)",
        default=1.2, min=0.0, max=3.0,
    )
    fly_speed: FloatProperty(
        name="Fly Speed",
        description="Left stick flying speed in meters per second at normal scale",
        default=6.5, min=0.1, max=10.0,
    )

    scale_world: BoolProperty(
        name="Scale World",
        description="With both hands on the world, also scale it (otherwise only move and turn)",
        default=False,
    )

    def draw(self, context):
        self.layout.prop(self, "record_sessions")
        self.layout.prop(self, "scale_world")
        self.layout.prop(self, "grab_boost")
        self.layout.prop(self, "fly_speed")
        self.layout.label(text=paths.recordings_dir())


def status_lines(view, current):
    if current is None:
        return ["Idle"]
    if view is None:
        return [f"Last run: {current.source.kind}, {current.status}"]
    stats = view["stats"]
    lines = [
        f"{view['kind']}: {view['status']}",
        f"{stats['fps']:.0f} fps, frame p95 {stats['interval_ms_p95']:.1f} ms",
        f"work {stats['work_ms_avg']:.2f} ms avg, {stats['work_ms_max']:.2f} ms max",
    ]
    if view["errors"]:
        lines.append(f"Errors: {view['errors']}")
    return lines


class VRMODELER_PT_main(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "VR Modeler"
    bl_label = "VR Modeler"

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        if bpy.app.build_options.xr_openxr:
            running = bpy.types.XrSessionState.is_running(context)
            col.operator("wm.xr_session_toggle", icon="HIDE_OFF",
                         text="Stop VR Session" if running else "Start VR Session")
        else:
            col.label(text="This Blender build has no OpenXR", icon="ERROR")
        col.operator("vrmodeler.simulate", icon="MOUSE_MOVE")
        col.operator("vrmodeler.replay", icon="PLAY")
        current = runtime.current()
        view = runtime.current_view()
        box = layout.box()
        for line in status_lines(view, current):
            box.label(text=line)
        if view is not None and view["kind"] != "xr":
            box.operator("vrmodeler.stop", icon="CANCEL")
        if current is not None and current.session.last_error:
            box.label(text=current.session.last_error[:60], icon="ERROR")
        prefs = paths.preferences()
        col = layout.column(align=True)
        if prefs is not None:
            col.prop(prefs, "record_sessions", icon="REC")
            col.prop(prefs, "grab_boost")
            col.prop(prefs, "fly_speed")
            col.prop(prefs, "scale_world")
        if current is not None and current.path:
            col.label(text=os.path.basename(current.path), icon="FILE")
            col.operator("vrmodeler.copy_recording_path", icon="COPYDOWN")
        col.operator("vrmodeler.open_recordings", icon="FILEBROWSER")


CLASSES = (VRMODELER_Preferences, VRMODELER_PT_main)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
