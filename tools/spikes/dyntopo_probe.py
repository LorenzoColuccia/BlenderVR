import json
import time

import bmesh
import bpy
import numpy as np
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

SCENE_NAME = "VRM Dyntopo Probe"
RADIUS = 0.15
POINTS = 20
EDGE_FACTORS = (1.0, 0.5, 0.25)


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


def mean_edge(mesh):
    pairs = np.empty(len(mesh.edges) * 2, dtype=np.int32)
    mesh.edges.foreach_get("vertices", pairs)
    points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", points)
    points = points.reshape(-1, 3)
    pairs = pairs.reshape(-1, 2)
    return float(np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1).mean())


def element(region, rv3d, location, index, t):
    mouse = view3d_utils.location_3d_to_region_2d(region, rv3d, Vector(location))
    mouse = (0.0, 0.0) if mouse is None else (mouse.x, mouse.y)
    return {"name": "", "location": location, "mouse": mouse, "mouse_event": mouse,
            "pressure": 1.0, "size": 50.0, "x_tilt": 0.0, "y_tilt": 0.0,
            "time": t, "is_start": index == 0}


def arc(count):
    angles = [-0.6 + 1.2 * i / max(1, count - 1) for i in range(count)]
    return [(float(np.sin(a)), -float(np.cos(a)), 0.0) for a in angles]


def stroke(ctx, region, rv3d, points):
    elements = [element(region, rv3d, p, i, i * 0.01) for i, p in enumerate(points)]
    start = time.perf_counter()
    with bpy.context.temp_override(**ctx):
        bpy.ops.sculpt.brush_stroke(stroke=elements, mode="NORMAL")
    return time.perf_counter() - start


def summary(times):
    ordered = sorted(times)
    return [round(ordered[0] * 1000, 2), round(ordered[len(ordered) // 2] * 1000, 2),
            round(ordered[-1] * 1000, 2)]


def set_mode(ctx, mode):
    with bpy.context.temp_override(**ctx):
        bpy.ops.object.mode_set(mode=mode)


def toggle(ctx):
    with bpy.context.temp_override(**ctx):
        bpy.ops.sculpt.dynamic_topology_toggle()


def measure(ctx, region, rv3d, obj, label):
    report = {"label": label}
    long_ms = stroke(ctx, region, rv3d, arc(POINTS)) * 1000.0
    times = [stroke(ctx, region, rv3d, [point]) for point in arc(POINTS)]
    report["long_stroke_ms"] = round(long_ms, 2)
    report["per_frame_ms_min_median_max"] = summary(times)
    report["verts_seen_in_sculpt_mode"] = len(obj.data.vertices)
    set_mode(ctx, "OBJECT")
    report["verts_after_leaving_sculpt_mode"] = len(obj.data.vertices)
    set_mode(ctx, "SCULPT")
    return report


def run(subdivisions=5):
    report = {"blender": bpy.app.version_string, "runs": []}
    window, area, region = view3d()
    rv3d = area.spaces.active.region_3d
    saved_view = (rv3d.view_location.copy(), rv3d.view_rotation.copy(), rv3d.view_distance,
                  rv3d.view_perspective)
    original = window.scene
    scene = bpy.data.scenes.new(SCENE_NAME)
    window.scene = scene
    ctx = {"window": window, "area": area, "region": region}
    paint = scene.tool_settings.sculpt
    saved = (paint.detail_type_method, paint.constant_detail_resolution)
    try:
        rv3d.view_location = (0.0, 0.0, 0.0)
        rv3d.view_rotation = Quaternion((0.7071068, 0.7071068, 0.0, 0.0))
        rv3d.view_distance = 4.0
        rv3d.view_perspective = "PERSP"
        rv3d.update()
        for factor in (None,) + EDGE_FACTORS:
            obj = build(scene, subdivisions)
            window.view_layer.objects.active = obj
            obj.select_set(True)
            set_mode(ctx, "SCULPT")
            brush = paint.brush
            sizes = (brush.use_locked_size, brush.unprojected_size, brush.falloff_shape)
            brush.use_locked_size, brush.unprojected_size, brush.falloff_shape = (
                "SCENE", RADIUS * 2.0, "SPHERE")
            try:
                label = "dyntopo off"
                if factor is not None:
                    edge = mean_edge(obj.data) * factor
                    paint.detail_type_method = "CONSTANT"
                    paint.constant_detail_resolution = 1.0 / edge
                    toggle(ctx)
                    label = f"dyntopo on, edge = {factor} x mean edge"
                start = len(obj.data.vertices)
                result = measure(ctx, region, rv3d, obj, label)
                result["start_verts"] = start
                report["runs"].append(result)
            finally:
                if obj.use_dynamic_topology_sculpting:
                    toggle(ctx)
                brush.use_locked_size, brush.unprojected_size, brush.falloff_shape = sizes
                set_mode(ctx, "OBJECT")
                mesh = obj.data
                bpy.data.objects.remove(obj)
                bpy.data.meshes.remove(mesh)
    finally:
        paint.detail_type_method, paint.constant_detail_resolution = saved
        window.scene = original
        bpy.data.scenes.remove(scene)
        rv3d.view_location, rv3d.view_rotation, rv3d.view_distance, rv3d.view_perspective = saved_view
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
