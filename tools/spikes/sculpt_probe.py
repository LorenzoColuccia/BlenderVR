import json
import time

import bmesh
import bpy
import numpy as np
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

SCENE_NAME = "VRM Sculpt Probe"
RADIUS = 0.15


def view3d():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                for region in area.regions:
                    if region.type == "WINDOW":
                        return window, area, region
    raise RuntimeError("no 3D viewport")


def build(scene, subdivisions):
    mesh = bpy.data.meshes.new("VRM Probe Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("VRM Probe", mesh)
    scene.collection.objects.link(obj)
    return obj


def coords(mesh):
    out = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", out)
    return out.reshape(-1, 3)


def element(region, rv3d, location, index, t):
    mouse = view3d_utils.location_3d_to_region_2d(region, rv3d, Vector(location))
    mouse = (0.0, 0.0) if mouse is None else (mouse.x, mouse.y)
    return {"name": "", "location": location, "mouse": mouse, "mouse_event": mouse,
            "pressure": 1.0, "size": 50.0, "x_tilt": 0.0, "y_tilt": 0.0,
            "time": t, "is_start": index == 0}


def arc(count):
    points = []
    for i in range(count):
        a = -0.6 + 1.2 * i / max(1, count - 1)
        points.append((float(np.sin(a)), -float(np.cos(a)), 0.0))
    return points


def stroke(ctx, region, rv3d, points):
    elements = [element(region, rv3d, p, i, i * 0.01) for i, p in enumerate(points)]
    start = time.perf_counter()
    with bpy.context.temp_override(**ctx):
        result = bpy.ops.sculpt.brush_stroke(stroke=elements, mode="NORMAL")
    return time.perf_counter() - start, sorted(result)


def numpy_dabs(obj, count):
    mesh = obj.data
    co = coords(mesh)
    normals = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertex_normals.foreach_get("vector", normals)
    normals = normals.reshape(-1, 3)
    times = []
    for i, center in enumerate(arc(count)):
        start = time.perf_counter()
        d = np.linalg.norm(co - np.array(center, dtype=np.float32), axis=1)
        mask = d < RADIUS
        falloff = (1.0 - d[mask] / RADIUS) ** 2
        co[mask] += normals[mask] * (0.01 * falloff)[:, None]
        mesh.vertices.foreach_set("co", co.ravel())
        mesh.update()
        times.append(time.perf_counter() - start)
    return times


def settings_snapshot(ts):
    brush = ts.sculpt.brush
    ups = ts.sculpt.unified_paint_settings
    return {
        "brush": (brush.use_locked_size, brush.unprojected_size, brush.falloff_shape),
        "ups": (ups.use_locked_size, ups.unprojected_size),
    }


def settings_apply(ts, snap):
    brush = ts.sculpt.brush
    ups = ts.sculpt.unified_paint_settings
    brush.use_locked_size, brush.unprojected_size, brush.falloff_shape = snap["brush"]
    ups.use_locked_size, ups.unprojected_size = snap["ups"]


def run(subdivisions=6, steps=20):
    report = {"blender": bpy.app.version_string}
    window, area, region = view3d()
    rv3d = area.spaces.active.region_3d
    saved_view = (rv3d.view_location.copy(), rv3d.view_rotation.copy(), rv3d.view_distance,
                  rv3d.view_perspective)
    original = window.scene
    scene = bpy.data.scenes.new(SCENE_NAME)
    window.scene = scene
    obj = build(scene, subdivisions)
    ts = scene.tool_settings
    ctx = {"window": window, "area": area, "region": region}
    snap = None
    try:
        view_layer = window.view_layer
        view_layer.objects.active = obj
        obj.select_set(True)
        rv3d.view_location = (0.0, 0.0, 0.0)
        rv3d.view_rotation = Quaternion((0.7071068, 0.7071068, 0.0, 0.0))
        rv3d.view_distance = 4.0
        rv3d.view_perspective = "PERSP"
        rv3d.update()
        report["verts"] = len(obj.data.vertices)
        with bpy.context.temp_override(**ctx):
            bpy.ops.object.mode_set(mode="SCULPT")
        snap = settings_snapshot(ts)
        report["brush"] = ts.sculpt.brush.name
        settings_apply(ts, {"brush": ("SCENE", RADIUS * 2.0, "SPHERE"),
                            "ups": ("SCENE", RADIUS * 2.0)})
        before = coords(obj.data).copy()
        long_time, long_result = stroke(ctx, region, rv3d, arc(steps))
        report["one_stroke_ms"] = round(long_time * 1000.0, 2)
        report["one_stroke_result"] = long_result
        with bpy.context.temp_override(**ctx):
            bpy.ops.object.mode_set(mode="OBJECT")
        after = coords(obj.data)
        report["moved_verts_one_stroke"] = int((np.linalg.norm(after - before, axis=1) > 1e-6).sum())
        with bpy.context.temp_override(**ctx):
            bpy.ops.object.mode_set(mode="SCULPT")
        times = []
        for point in arc(steps):
            t, _ = stroke(ctx, region, rv3d, [point])
            times.append(t)
        report["per_frame_strokes_ms"] = [round(min(times) * 1000, 2), round(sorted(times)[len(times) // 2] * 1000, 2), round(max(times) * 1000, 2)]
        with bpy.context.temp_override(**ctx):
            bpy.ops.object.mode_set(mode="OBJECT")
        moved = int((np.linalg.norm(coords(obj.data) - after, axis=1) > 1e-6).sum())
        report["moved_verts_per_frame"] = moved
        dabs = numpy_dabs(obj, steps)
        report["numpy_dab_ms"] = [round(min(dabs) * 1000, 2), round(sorted(dabs)[len(dabs) // 2] * 1000, 2), round(max(dabs) * 1000, 2)]
    finally:
        if snap is not None:
            settings_apply(ts, snap)
        if obj.mode != "OBJECT":
            with bpy.context.temp_override(**ctx):
                bpy.ops.object.mode_set(mode="OBJECT")
        window.scene = original
        mesh = obj.data
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        rv3d.view_location, rv3d.view_rotation, rv3d.view_distance, rv3d.view_perspective = saved_view
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
