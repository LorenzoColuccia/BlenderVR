import time

import bmesh
import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

from . import edit_shapes, theme

MAX_VERTS = 300000
MIN_REBUILD = 1.0 / 60.0
COST_FACTOR = 4.0
REFRESH = 2.0
FORCE_REFRESH = 30.0
DEPTH_BIAS = {"faces": 0.0001, "edges": 0.0002, "verts": 0.0003}
SIZE = {"faces": 0.0, "edges": 1.1, "verts": 3.2}
HOVER_SIZE = {"faces": 0.0, "edges": 2.2, "verts": 5.5}
HOVER_COLOR = (1.0, 1.0, 1.0, 0.9)
VERTEX = """
void main()
{
  vec4 p = ModelViewProjection * vec4(pos, 1.0);
  vec2 offset = corner * Size;
  if (Lines > 0.5) {
    vec4 o = ModelViewProjection * vec4(other, 1.0);
    vec2 a = p.xy / max(abs(p.w), 1e-6) / PixelSize;
    vec2 b = o.xy / max(abs(o.w), 1e-6) / PixelSize;
    vec2 d = b - a;
    float size = length(d);
    d = size > 1e-6 ? d / size : vec2(1.0, 0.0);
    offset = vec2(-d.y, d.x) * corner.x * Size;
  }
  gl_Position = p;
  gl_Position.xy += offset * PixelSize * p.w;
  gl_Position.z -= DepthBias * p.w;
  finalColor = color;
}
"""
FRAGMENT = """
void main()
{
  FragColor = finalColor;
}
"""
STATE = {"version": 0, "geometry": 0, "shader": None, "failed": "", "cache": None,
         "arrays": None, "clock": time.perf_counter}


def mark_changed(geometry=True):
    STATE["version"] += 1
    if geometry:
        STATE["geometry"] += 1


def version():
    return STATE["version"]


def geometry_version():
    return STATE["geometry"]


def shader():
    if STATE["shader"] is None and not STATE["failed"]:
        try:
            iface = gpu.types.GPUStageInterfaceInfo("vrm_edit_iface")
            iface.smooth("VEC4", "finalColor")
            info = gpu.types.GPUShaderCreateInfo()
            for kind, name in (("MAT4", "ModelViewProjection"), ("VEC2", "PixelSize"), ("FLOAT", "Size"), ("FLOAT", "Lines"),
                               ("FLOAT", "DepthBias")):
                info.push_constant(kind, name)
            for slot, (kind, name) in enumerate((("VEC3", "pos"), ("VEC3", "other"),
                                                 ("VEC2", "corner"), ("VEC4", "color"))):
                info.vertex_in(slot, kind, name)
            info.vertex_out(iface)
            info.fragment_out(0, "VEC4", "FragColor")
            info.vertex_source(VERTEX)
            info.fragment_source(FRAGMENT)
            STATE["shader"] = gpu.shader.create_from_info(info)
        except Exception as error:
            STATE["failed"] = str(error) or type(error).__name__
    return STATE["shader"]


def read(seq, name, count, dtype, width=1):
    values = np.zeros(count * width, dtype=dtype)
    if count:
        seq.foreach_get(name, values)
    return values.reshape(-1, width) if width > 1 else values


def mesh_arrays(obj):
    obj.update_from_editmode()
    mesh = obj.data
    nv, ne = len(mesh.vertices), len(mesh.edges)
    mesh.calc_loop_triangles()
    nt = len(mesh.loop_triangles)
    tri_poly = read(mesh.loop_triangles, "polygon_index", nt, np.int32)
    psel = read(mesh.polygons, "select", len(mesh.polygons), bool)
    phide = read(mesh.polygons, "hide", len(mesh.polygons), bool)
    return (read(mesh.vertices, "co", nv, np.float32, 3), read(mesh.vertices, "select", nv, bool),
            read(mesh.vertices, "hide", nv, bool), read(mesh.edges, "vertices", ne, np.int32, 2),
            read(mesh.edges, "select", ne, bool), read(mesh.edges, "hide", ne, bool),
            read(mesh.loop_triangles, "vertices", nt, np.int32, 3),
            psel[tri_poly] & ~phide[tri_poly] if nt else np.zeros(0, bool))


def batches(parts):
    program = shader()
    return {name: batch_for_shader(program, "TRIS", attrs, indices=index)
            for name, (attrs, index) in parts.items()}


def signature(obj):
    mesh = obj.data
    bm = bmesh.from_edit_mesh(mesh)
    return (len(bm.verts), len(bm.edges), len(bm.faces), mesh.total_vert_sel,
            mesh.total_edge_sel, mesh.total_face_sel)


def stale(found, obj, now):
    age = now - found["time"]
    if found["name"] != obj.name or age >= FORCE_REFRESH:
        return True
    if found["version"] != STATE["version"]:
        return age >= max(MIN_REBUILD, COST_FACTOR * found["cost"])
    if now - found["checked"] >= REFRESH:
        found["checked"] = now
        return signature(obj) != found["signature"]
    return False


def prepare(name):
    obj = bpy.data.objects.get(name) if name else None
    if obj is None or obj.mode != "EDIT":
        STATE["arrays"] = None
        return
    now = STATE["clock"]()
    found = STATE["arrays"]
    if found is not None and not stale(found, obj, now):
        return
    parts = {}
    if len(obj.data.vertices) <= MAX_VERTS:
        parts = edit_shapes.mesh_parts(*mesh_arrays(obj), theme.edit_colors())
    STATE["arrays"] = {"name": obj.name, "version": STATE["version"], "time": now,
                       "checked": now, "signature": signature(obj),
                       "cost": STATE["clock"]() - now, "parts": parts}


def current(obj):
    found = STATE["arrays"]
    if found is None or found["name"] != obj.name:
        return {}
    cache = STATE["cache"]
    if cache is None or cache["source"] is not found:
        cache = {"source": found, "batches": batches(found["parts"])}
        STATE["cache"] = cache
    return cache["batches"]


def draw_batches(found, matrix, sizes, scale):
    program = shader()
    viewport = gpu.state.viewport_get()
    view_projection = gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()
    gpu.state.blend_set("ALPHA")
    program.bind()
    program.uniform_float("ModelViewProjection", view_projection @ matrix)
    program.uniform_float("PixelSize", (2.0 / max(viewport[2], 1), 2.0 / max(viewport[3], 1)))
    for name in ("faces", "edges", "verts"):
        if name in found:
            program.uniform_float("Size", sizes[name] * scale)
            program.uniform_float("Lines", 1.0 if name == "edges" else 0.0)
            program.uniform_float("DepthBias", DEPTH_BIAS[name])
            found[name].draw(program)


def draw(view, region):
    name = view.get("edit_target")
    obj = bpy.data.objects.get(name) if name else None
    if obj is None or obj.mode != "EDIT" or shader() is None:
        return
    scale = max(1.0, gpu.state.viewport_get()[3] / 1000.0)
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(False)
    if region == "XR":
        draw_batches(current(obj), obj.matrix_world, SIZE, scale)
    for element in view.get("edit_hover", ()):
        parts = edit_shapes.hover_parts(element, HOVER_COLOR)
        draw_batches(batches(parts), Matrix.Identity(4), HOVER_SIZE, scale)
