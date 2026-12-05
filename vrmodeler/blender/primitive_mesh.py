import math

import bmesh
import numpy as np

SEGMENTS = 32
RINGS = 16
CACHE = {}
MAJOR = 0.375
MINOR = 0.125
MONKEY_SCALE = 0.5


def torus(bm, major_segments=SEGMENTS, minor_segments=RINGS):
    ring = []
    for i in range(major_segments):
        a = 2.0 * math.pi * i / major_segments
        row = []
        for j in range(minor_segments):
            b = 2.0 * math.pi * j / minor_segments
            reach = MAJOR + MINOR * math.cos(b)
            row.append(bm.verts.new((reach * math.cos(a), reach * math.sin(a),
                                     MINOR * math.sin(b))))
        ring.append(row)
    for i in range(major_segments):
        for j in range(minor_segments):
            a, b = ring[i], ring[(i + 1) % major_segments]
            k = (j + 1) % minor_segments
            bm.faces.new((a[j], b[j], b[k], a[k]))


def build(kind):
    bm = bmesh.new()
    if kind == "cube":
        bmesh.ops.create_cube(bm, size=1.0)
    elif kind == "uv_sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=SEGMENTS, v_segments=RINGS, radius=0.5)
    elif kind == "ico_sphere":
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    elif kind in ("cylinder", "cone"):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=SEGMENTS, radius1=0.5,
                              radius2=0.5 if kind == "cylinder" else 0.0, depth=1.0)
    elif kind == "torus":
        torus(bm)
    elif kind == "plane":
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    elif kind == "monkey":
        bmesh.ops.create_monkey(bm)
        bmesh.ops.scale(bm, vec=(MONKEY_SCALE,) * 3, verts=bm.verts)
    else:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    points = np.array([tuple(v.co) for v in bm.verts], dtype=np.float32)
    triangles = np.array([[v.index for v in face.verts] for face in bm.faces], dtype=np.int32)
    bm.free()
    return points, triangles


def mesh(kind):
    if kind not in CACHE:
        CACHE[kind] = build(kind)
    return CACHE[kind]


def closed(kind):
    return kind != "plane"
