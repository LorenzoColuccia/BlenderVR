import os

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy_extras import view3d_utils
from bpy_extras.io_utils import ImportHelper
from mathutils import Vector

from ..core import recording
from ..core.sculpt import TIP
from ..core.simhand import MIN_DEPTH
from . import paths, runtime
from .scene import BlenderScene
from .sources import ReplaySource, SimSource

KEYS = {"S": "stick_click"}
MOUSE = {"LEFTMOUSE": "trigger", "RIGHTMOUSE": "squeeze"}
WHEEL = {"WHEELUPMOUSE": 1.15, "WHEELDOWNMOUSE": 1.0 / 1.15}


def view_under_mouse(context, event):
    for area in context.window.screen.areas:
        if area.type != "VIEW_3D":
            continue
        for region in area.regions:
            inside_x = region.x <= event.mouse_x < region.x + region.width
            inside_y = region.y <= event.mouse_y < region.y + region.height
            if region.type == "WINDOW" and inside_x and inside_y:
                return region, area.spaces.active.region_3d
    return None, None


def surface_depth(context, origin, direction):
    obj = context.view_layer.objects.active
    if obj is None or obj.mode != "SCULPT":
        return None
    hit, location, _, _, _, _ = context.scene.ray_cast(
        context.evaluated_depsgraph_get(), origin, direction)
    if not hit:
        return None
    return max(MIN_DEPTH, (location - origin).length - TIP)


class VRMODELER_OT_simulate(bpy.types.Operator):
    bl_idname = "vrmodeler.simulate"
    bl_label = "Simulate Controllers"
    bl_description = "Drive the VR tools with mouse and keyboard, without a headset"

    @classmethod
    def poll(cls, context):
        return context.window is not None and not bpy.types.XrSessionState.is_running(context)

    def invoke(self, context, event):
        self.source = SimSource()
        runtime.start(self.source, record=paths.record_enabled())
        self.point(context, event)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def point(self, context, event):
        region, rv3d = view_under_mouse(context, event)
        if region is None:
            return
        coord = (event.mouse_x - region.x, event.mouse_y - region.y)
        origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)
        direction = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)
        view = rv3d.view_matrix.inverted()
        loc, rot, _ = view.decompose()
        up = view.to_3x3() @ Vector((0.0, 1.0, 0.0))
        depth = surface_depth(context, origin, direction)
        if depth is not None:
            self.source.sim.depth = depth
        self.source.sim.point((tuple(loc), tuple(rot)), tuple(origin), tuple(direction), tuple(up))

    def modal(self, context, event):
        current = runtime.current()
        if current is None or not current.active or current.source is not self.source:
            return {"CANCELLED"}
        sim = self.source.sim
        if event.type == "ESC" and event.value == "PRESS":
            runtime.stop("simulator closed")
            return {"FINISHED"}
        if event.type == "MOUSEMOVE":
            self.point(context, event)
            return {"PASS_THROUGH"}
        if view_under_mouse(context, event)[0] is None:
            return {"PASS_THROUGH"}
        if event.type in MOUSE and event.value in {"PRESS", "RELEASE"}:
            sim.set_button(MOUSE[event.type], event.value == "PRESS")
            return {"RUNNING_MODAL"}
        if event.type in KEYS and event.value in {"PRESS", "RELEASE"}:
            sim.set_button(KEYS[event.type], event.value == "PRESS")
            return {"RUNNING_MODAL"}
        if event.type == "TAB" and event.value == "PRESS":
            sim.switch_hand()
            self.point(context, event)
            return {"RUNNING_MODAL"}
        if event.type in WHEEL and not event.ctrl:
            sim.change_depth(WHEEL[event.type])
            self.point(context, event)
            return {"RUNNING_MODAL"}
        return {"PASS_THROUGH"}


class VRMODELER_OT_replay(bpy.types.Operator, ImportHelper):
    bl_idname = "vrmodeler.replay"
    bl_label = "Replay Recording"
    bl_description = "Play back a recorded session through the VR tools"
    bl_options = {"REGISTER", "UNDO"}
    filename_ext = ".gz"
    filter_glob: StringProperty(default="*.jsonl.gz", options={"HIDDEN"})
    restore_scene: BoolProperty(name="Restore Object Positions", default=True,
                                description="Put objects back where they were when recording started")
    realtime: BoolProperty(name="Real Time", default=True,
                           description="Play at recorded speed instead of as fast as possible")

    def invoke(self, context, event):
        self.filepath = os.path.join(paths.recordings_dir(), "")
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        rec = recording.read(self.filepath)
        if not rec.frames:
            self.report({"ERROR"}, "No frames in this recording")
            return {"CANCELLED"}
        if self.restore_scene:
            missing = BlenderScene().restore(rec.header.get("scene", []))
            if missing:
                self.report({"WARNING"}, f"{len(missing)} recorded objects not found")
        runtime.start(ReplaySource(rec, self.realtime), record=False)
        self.report({"INFO"}, f"Replaying {len(rec.frames)} frames")
        return {"FINISHED"}


class VRMODELER_OT_stop(bpy.types.Operator):
    bl_idname = "vrmodeler.stop"
    bl_label = "Stop"
    bl_description = "Stop the simulator or replay"

    def execute(self, context):
        runtime.stop("stopped by user")
        return {"FINISHED"}


class VRMODELER_OT_open_recordings(bpy.types.Operator):
    bl_idname = "vrmodeler.open_recordings"
    bl_label = "Open Recordings Folder"
    bl_description = "Open the folder with the session recordings"

    def execute(self, context):
        bpy.ops.wm.path_open(filepath=paths.recordings_dir())
        return {"FINISHED"}


class VRMODELER_OT_copy_recording_path(bpy.types.Operator):
    bl_idname = "vrmodeler.copy_recording_path"
    bl_label = "Copy Recording Path"
    bl_description = "Copy the path of the latest recording to the clipboard"

    def execute(self, context):
        current = runtime.current()
        if current is None or not current.path:
            self.report({"WARNING"}, "No recording yet")
            return {"CANCELLED"}
        context.window_manager.clipboard = current.path
        self.report({"INFO"}, current.path)
        return {"FINISHED"}


CLASSES = (
    VRMODELER_OT_simulate,
    VRMODELER_OT_replay,
    VRMODELER_OT_stop,
    VRMODELER_OT_open_recordings,
    VRMODELER_OT_copy_recording_path,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
