import time

import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader

from ..core import overlay
from ..core.blade import plane as cut_plane
from . import surface_shader

MASK_NAME = ".sculpt_mask"
MIN_REBUILD = 0.25
REFRESH = 2.0
XR_MASK_STRENGTH = 0.75
DEPTH_BIAS = 0.00015
ACTIVE_BIAS = 4.0
RING_MAX_VERTICES = 1000000
LINE_WIDTH = 0.003
NO_RING = {"center": (0.0, 0.0, 0.0), "radius": 1.0, "color": (0.0, 0.0, 0.0, 0.0),
           "state": "ready"}
STATE = {"version": 0, "shader": None, "failed": "", "cache": None}


def mark_changed():
    STATE["version"] += 1


def shader():
    if STATE["shader"] is None and not STATE["failed"]:
        try:
            iface = gpu.types.GPUStageInterfaceInfo("vrm_surface_iface")
            iface.smooth("VEC3", "worldPos")
            iface.smooth("FLOAT", "maskValue")
            info = gpu.types.GPUShaderCreateInfo()
            for kind, name in surface_shader.UNIFORMS:
                info.push_constant(kind, name)
            info.vertex_in(0, "VEC3", "pos")
            info.vertex_in(1, "FLOAT", "maskv")
            info.vertex_out(iface)
            info.fragment_out(0, "VEC4", "FragColor")
            info.vertex_source(surface_shader.VERTEX)
            info.fragment_source(surface_shader.FRAGMENT)
            STATE["shader"] = gpu.shader.create_from_info(info)
        except Exception as error:
            STATE["failed"] = str(error) or type(error).__name__
    return STATE["shader"]


def read_mask(obj):
    mesh = obj.data
    count = len(mesh.vertices)
    mask = np.zeros(count, dtype=np.float32)
    attribute = mesh.attributes.get(MASK_NAME)
    if attribute is not None and attribute.domain == "POINT" and len(attribute.data) == count:
        attribute.data.foreach_get("value", mask)
    return mask


def mesh_arrays(obj, triangles=None):
    mesh = obj.data
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    mask = read_mask(obj)
    if triangles is None:
        mesh.calc_loop_triangles()
        triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", triangles)
        triangles = triangles.reshape(-1, 3)
    return positions.reshape(-1, 3), mask, triangles


def rebuild(obj, cache, now):
    mesh = obj.data
    key = (obj.name, len(mesh.vertices), len(mesh.polygons))
    reuse = cache["triangles"] if cache and cache["key"] == key else None
    positions, mask, triangles = mesh_arrays(obj, reuse)
    batch = batch_for_shader(shader(), "TRIS", {"pos": positions, "maskv": mask},
                             indices=triangles)
    return {"key": key, "triangles": triangles, "batch": batch, "has_mask": bool(mask.max() > 0.0),
            "version": STATE["version"], "time": now}


def current(obj, want_cut, painting=False, want_geometry=False):
    cache = STATE["cache"]
    now = time.perf_counter()
    if painting and cache is not None and cache["key"][0] == obj.name:
        return cache
    wanted = want_cut or want_geometry
    stale = (cache is None or cache["key"][0] != obj.name
             or (cache["version"] != STATE["version"] and now - cache["time"] > MIN_REBUILD)
             or (now - cache["time"] > REFRESH
                 and (want_cut or cache["has_mask"] or cache["batch"] is None)))
    if stale and not wanted and not read_mask(obj).any():
        cache = {"key": (obj.name, -1, -1), "triangles": None, "batch": None, "has_mask": False,
                 "version": STATE["version"], "time": now}
    elif stale or (wanted and cache["batch"] is None):
        cache = rebuild(obj, cache, now)
    STATE["cache"] = cache
    return cache


def pick_cut(view):
    blades = view.get("blades", ())
    armed = [b for b in blades if b["state"] == "armed"]
    right = [b for b in blades if b["side"] == "right"]
    chosen = (armed or right or list(blades) or [None])[0]
    return chosen


def cut_flag(cut):
    if cut is None:
        return 0.0
    return 2.0 if cut["state"] == "armed" else 1.0


def pass_uniforms(program, cut, strength, ring):
    ring = ring or NO_RING
    program.uniform_float("CutPlane", cut_plane(cut) if cut is not None else (0.0, 0.0, 1.0, 0.0))
    program.uniform_float("CutWidth", LINE_WIDTH * (cut["scale"] if cut else 1.0))
    program.uniform_float("CutEnabled", cut_flag(cut))
    program.uniform_float("MaskStrength", strength)
    program.uniform_float("RingCenter", tuple(ring["center"]) + (ring["radius"],))
    program.uniform_float("RingColor", ring["color"])
    program.uniform_float("DepthBias", DEPTH_BIAS * (ACTIVE_BIAS if ring["state"] == "active"
                                                      else 1.0))


def draw(view, region):
    name = view.get("sculpt_target")
    obj = bpy.data.objects.get(name) if name else None
    if obj is None or obj.mode != "SCULPT" or obj.type != "MESH" or shader() is None:
        return
    xr = region == "XR"
    cut = pick_cut(view)
    if cut is None and not xr:
        return
    rings = overlay.brush_rings(view) if xr and len(obj.data.vertices) <= RING_MAX_VERTICES else []
    painting = any(b.get("state") == "active" for b in view.get("brushes", ()))
    cache = current(obj, cut is not None, painting, bool(rings))
    strength = XR_MASK_STRENGTH if xr and cache["has_mask"] else 0.0
    todo = [(cut, strength, None)] if cut is not None or strength > 0.0 else []
    todo += [(None, 0.0, ring) for ring in rings]
    if cache["batch"] is None or not todo:
        return
    program = STATE["shader"]
    view_projection = gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(False)
    for pass_cut, pass_strength, ring in todo:
        program.bind()
        program.uniform_float("ObjectMatrix", obj.matrix_world)
        program.uniform_float("ViewProjectionMatrix", view_projection)
        pass_uniforms(program, pass_cut, pass_strength, ring)
        cache["batch"].draw(program)
