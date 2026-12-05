import time

import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader

from ..core.blade import plane as cut_plane

MASK_NAME = ".sculpt_mask"
MIN_REBUILD = 0.25
REFRESH = 2.0
XR_MASK_STRENGTH = 0.75
DEPTH_BIAS = 0.00015
LINE_COLOR = (1.0, 0.85, 0.15, 1.0)
SIDE_COLOR = {"ready": (1.0, 0.2, 0.2, 0.3), "armed": (1.0, 0.15, 0.15, 0.5)}
LINE_WIDTH = 0.003
VERTEX = """
void main()
{
  vec4 world = ObjectMatrix * vec4(pos, 1.0);
  worldPos = world.xyz;
  maskValue = maskv;
  gl_Position = ViewProjectionMatrix * world;
  gl_Position.z -= DepthBias * gl_Position.w;
}
"""
FRAGMENT = """
void main()
{
  vec4 color = vec4(0.0, 0.0, 0.0, MaskStrength * maskValue);
  if (CutEnabled > 0.5) {
    float side = dot(worldPos, CutPlane.xyz) - CutPlane.w;
    if (abs(side) < CutWidth) {
      color = LineColor;
    }
    else if (side > 0.0) {
      color = vec4(mix(color.rgb, SideColor.rgb, SideColor.a),
                   1.0 - (1.0 - color.a) * (1.0 - SideColor.a));
    }
  }
  if (color.a <= 0.002) {
    discard;
  }
  FragColor = color;
}
"""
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
            for kind, name in (("MAT4", "ObjectMatrix"), ("MAT4", "ViewProjectionMatrix"),
                               ("VEC4", "CutPlane"), ("VEC4", "LineColor"),
                               ("VEC4", "SideColor"), ("FLOAT", "CutWidth"),
                               ("FLOAT", "CutEnabled"), ("FLOAT", "MaskStrength"),
                               ("FLOAT", "DepthBias")):
                info.push_constant(kind, name)
            info.vertex_in(0, "VEC3", "pos")
            info.vertex_in(1, "FLOAT", "maskv")
            info.vertex_out(iface)
            info.fragment_out(0, "VEC4", "FragColor")
            info.vertex_source(VERTEX)
            info.fragment_source(FRAGMENT)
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


def current(obj, want_cut, painting=False):
    cache = STATE["cache"]
    now = time.perf_counter()
    if painting and cache is not None and cache["key"][0] == obj.name:
        return cache
    stale = (cache is None or cache["key"][0] != obj.name
             or (cache["version"] != STATE["version"] and now - cache["time"] > MIN_REBUILD)
             or now - cache["time"] > REFRESH)
    if stale and not want_cut and not read_mask(obj).any():
        cache = {"key": (obj.name, -1, -1), "triangles": None, "batch": None, "has_mask": False,
                 "version": STATE["version"], "time": now}
    elif stale or (want_cut and cache["batch"] is None):
        cache = rebuild(obj, cache, now)
    STATE["cache"] = cache
    return cache


def pick_cut(view):
    blades = view.get("blades", ())
    armed = [b for b in blades if b["state"] == "armed"]
    right = [b for b in blades if b["side"] == "right"]
    chosen = (armed or right or list(blades) or [None])[0]
    return chosen


def draw(view, region):
    name = view.get("sculpt_target")
    obj = bpy.data.objects.get(name) if name else None
    if obj is None or obj.mode != "SCULPT" or obj.type != "MESH" or shader() is None:
        return
    cut = pick_cut(view)
    if cut is None and region != "XR":
        return
    painting = any(b.get("state") == "active" for b in view.get("brushes", ()))
    cache = current(obj, cut is not None, painting)
    strength = XR_MASK_STRENGTH if region == "XR" and cache["has_mask"] else 0.0
    if cache["batch"] is None or (cut is None and strength == 0.0):
        return
    program = STATE["shader"]
    view_projection = gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()
    program.bind()
    program.uniform_float("ObjectMatrix", obj.matrix_world)
    program.uniform_float("ViewProjectionMatrix", view_projection)
    program.uniform_float("CutPlane", cut_plane(cut) if cut is not None else (0.0, 0.0, 1.0, 0.0))
    program.uniform_float("LineColor", LINE_COLOR)
    program.uniform_float("SideColor", SIDE_COLOR[cut["state"]] if cut else SIDE_COLOR["ready"])
    program.uniform_float("CutWidth", LINE_WIDTH * (cut["scale"] if cut else 1.0))
    program.uniform_float("CutEnabled", 1.0 if cut is not None else 0.0)
    program.uniform_float("MaskStrength", strength)
    program.uniform_float("DepthBias", DEPTH_BIAS)
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(False)
    cache["batch"].draw(program)
