import time

import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

from ..core import lens as rules
from . import lens_select, lens_shader, shaderkit, surface

LINE_WIDTH = 2.0
LINE_COLOR = (0.3, 0.9, 1.0, 0.9)
DEPTH_BIAS = 0.0004
ACTIVE_BIAS = 3.0
MIN_SCALE = 1e-6
STATE = {"shader": None, "failed": "", "zones": {}}


def shader():
    return shaderkit.make(STATE, "vrm_lens", lens_shader.UNIFORMS,
                          (("VEC3", "posA"), ("VEC3", "posB"), ("VEC2", "corner")),
                          (("VEC3", "localPos"), ("FLOAT", "across"), ("FLOAT", "edgePixels")),
                          lens_shader.VERTEX, lens_shader.FRAGMENT)


def forget():
    STATE["zones"].clear()


def release():
    STATE["zones"].clear()
    STATE["shader"] = None


def smallest_scale(obj):
    return min(abs(value) for value in obj.matrix_world.to_scale())


def mean_scale(obj):
    return abs(obj.matrix_world.determinant()) ** (1.0 / 3.0)


def build(obj, target, key, version, now):
    zone = {"key": key, "version": version, "time": now, "wanted": target["radius"],
            "center": target["center"], "reach": 0.0, "effective": 0.0, "batch": None,
            "count": 0}
    smallest = smallest_scale(obj)
    if smallest < MIN_SCALE:
        return zone
    local = obj.matrix_world.inverted() @ Vector(target["center"])
    positions = lens_select.point_positions(obj.data)
    picked, covered = lens_select.pick(positions, lens_select.edge_pairs(obj.data), tuple(local),
                                       target["radius"] * rules.MARGIN / smallest,
                                       rules.MAX_EDGES)
    reach = covered * smallest
    zone.update(reach=reach, effective=min(target["radius"], reach / rules.MARGIN),
                count=len(picked))
    if len(picked):
        content, indices = lens_select.quads(positions, picked)
        zone["batch"] = batch_for_shader(shader(), "TRIS", content, indices=indices)
    return zone


def refreshed(obj, target, key, now):
    zone = STATE["zones"].get(target["side"])
    version = surface.STATE["version"]
    if rules.stale(zone, key, version, target["center"], target["radius"], now):
        zone = build(obj, target, key, version, now)
        STATE["zones"][target["side"]] = zone
    return zone


def sculpt_object(view):
    name = view.get("sculpt_target")
    obj = bpy.data.objects.get(name) if name else None
    if obj is None or obj.type != "MESH" or obj.mode != "SCULPT":
        return None
    return obj


def pass_uniforms(program, obj, projection, viewport, target, zone):
    scale = mean_scale(obj)
    local = obj.matrix_world.inverted() @ Vector(target["center"])
    program.bind()
    program.uniform_float("ModelViewProjection", projection @ obj.matrix_world)
    program.uniform_float("LensCenter", tuple(local) + (zone["effective"] / scale,))
    program.uniform_float("LineColor", LINE_COLOR)
    program.uniform_float("ViewportSize", viewport)
    program.uniform_float("LineWidth", LINE_WIDTH)
    bias = ACTIVE_BIAS if target["state"] == "active" else 1.0
    program.uniform_float("DepthBias", DEPTH_BIAS * bias)


def draw(view, region):
    obj = sculpt_object(view)
    if region != "XR" or obj is None or rules.clean(view.get("lens")) == "off":
        STATE["zones"].clear()
        return
    targets = rules.targets(view)
    mesh = obj.data
    program = shader()
    if not targets or len(mesh.vertices) > rules.MAX_VERTICES or program is None:
        return
    _, _, width, height = gpu.state.viewport_get()
    if width <= 0 or height <= 0:
        return
    key = (obj.name, len(mesh.vertices), len(mesh.edges))
    now = time.perf_counter()
    projection = gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(False)
    gpu.state.face_culling_set("NONE")
    for target in targets:
        zone = refreshed(obj, target, key, now)
        if zone["batch"] is not None:
            pass_uniforms(program, obj, projection, (float(width), float(height)), target, zone)
            zone["batch"].draw(program)
