import time
import traceback

import bpy
from bpy.app.handlers import persistent

from ..core.recording import Recorder
from ..core.session import Session
from ..core.toolstate import SHAPE
from . import actionmap, draw, edit_overlay, paths, thumbs
from .scene import BlenderScene
from .sources import XrSource

STATE = {"runtime": None}


class Runtime:
    def __init__(self, source, record):
        self.source = source
        self.scene = BlenderScene()
        self.scene.brush_catalog()
        self.scene.bridge.align_view = source.kind != "sim"
        self.path = ""
        recorder = None
        if record:
            self.path = paths.new_recording_path(source.kind)
            recorder = Recorder(self.path, paths.header(source.kind, self.scene))
        self.session = Session(self.scene, recorder=recorder, haptics=self.pulse,
                               navigator=source.navigator, settings=paths.settings())
        if self.scene.current_mode() == "EDIT":
            self.scene.set_mode("OBJECT")
        self.session.tool_state.choose(SHAPE)
        self.active = True
        self.status = "waiting"
        self.timer = self.tick
        self.cached_view = None
        for note in source.notes():
            self.note(note)

    def note(self, text):
        print(f"VR Modeler: {text}")
        if self.session.recorder is not None:
            self.session.recorder.note("n", {"text": text})

    def pulse(self, side, amplitude, duration):
        self.source.pulse(bpy.context, side, amplitude, duration)

    def tick(self):
        if not self.active:
            return None
        try:
            frame = self.source.read(bpy.context)
            if frame is None:
                if self.source.finished:
                    self.stop("finished")
                    return None
                return self.source.wait_interval
            if self.status != "running":
                self.status = "running"
                for note in self.source.notes():
                    self.note(note)
            self.session.step(frame)
            edit_overlay.prepare(self.session.scene.edit_target())
            thumbs.pump()
            self.cached_view = None
        except Exception:
            text = traceback.format_exc()
            keep_going = self.session.fail(text)
            if self.session.logged:
                print(text)
            if not keep_going:
                self.stop("stopped after repeated errors")
                return None
        draw.tag_redraw()
        return self.source.interval

    def stop(self, reason, commit=True):
        if not self.active:
            return
        self.active = False
        self.status = reason
        self.session.close(commit=commit)
        if self.source.navigator is not None:
            self.source.navigator.restore()
        self.scene.close()
        draw.tag_redraw(force=True)

    def view(self):
        if self.cached_view is None:
            self.cached_view = self.build_view()
        return self.cached_view

    def build_view(self):
        data = self.session.view()
        data["kind"] = self.source.kind
        data["status"] = self.status
        data["path"] = self.path
        progress = getattr(self.source, "progress", None)
        data["progress"] = progress() if progress else None
        return data


def current():
    return STATE["runtime"]


def current_view():
    runtime = current()
    if runtime is None or not runtime.active:
        return None
    return runtime.view()


def start(source, record):
    stop("replaced")
    runtime = Runtime(source, record)
    STATE["runtime"] = runtime
    bpy.app.timers.register(runtime.timer, first_interval=0.0)
    draw.enable(current_view)
    return runtime


def stop(reason="stopped"):
    runtime = current()
    if runtime is not None:
        runtime.stop(reason)


def run_ticks(limit, sleep=0.0):
    runtime = current()
    for _ in range(limit):
        if runtime is None or runtime.tick() is None:
            break
        if sleep:
            time.sleep(sleep)
    return runtime


@persistent
def on_xr_start(_context):
    context = bpy.context
    context.window_manager.xr_session_settings.show_custom_overlays = True
    error = actionmap.build(context)
    start(XrSource(error), record=paths.record_enabled())


@persistent
def on_load_pre(_context):
    stop("file loaded")


def register():
    bpy.app.handlers.xr_session_start_pre.append(on_xr_start)
    bpy.app.handlers.load_pre.append(on_load_pre)


def unregister():
    stop("add-on disabled")
    thumbs.stop()
    for handlers, fn in ((bpy.app.handlers.xr_session_start_pre, on_xr_start),
                         (bpy.app.handlers.load_pre, on_load_pre)):
        if fn in handlers:
            handlers.remove(fn)
    runtime = current()
    if runtime is not None and bpy.app.timers.is_registered(runtime.timer):
        bpy.app.timers.unregister(runtime.timer)
    draw.disable()
