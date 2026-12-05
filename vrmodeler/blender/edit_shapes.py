import numpy as np

CORNERS = np.array([(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)], dtype=np.float32)
QUAD = np.array([0, 1, 2, 0, 2, 3], dtype=np.int32)
LINE_SIDES = np.array([(1.0, 0.0), (-1.0, 0.0), (-1.0, 0.0), (1.0, 0.0)], dtype=np.float32)


def colors(mask, on, off):
    out = np.empty((len(mask), 4), dtype=np.float32)
    out[:] = off
    out[mask] = on
    return out


def points(positions, rgba):
    count = len(positions)
    pos = np.repeat(positions, 4, axis=0).astype(np.float32)
    corner = np.tile(CORNERS, (count, 1))
    color = np.repeat(rgba, 4, axis=0)
    index = (np.arange(count, dtype=np.int32)[:, None] * 4 + QUAD).reshape(-1, 3)
    return {"pos": pos, "other": pos, "corner": corner, "color": color}, index


def lines(starts, ends, rgba):
    count = len(starts)
    pos = np.stack([starts, starts, ends, ends], axis=1).reshape(-1, 3).astype(np.float32)
    other = np.stack([ends, ends, starts, starts], axis=1).reshape(-1, 3).astype(np.float32)
    corner = np.tile(LINE_SIDES, (count, 1))
    color = np.repeat(rgba, 4, axis=0)
    index = (np.arange(count, dtype=np.int32)[:, None] * 4 + QUAD).reshape(-1, 3)
    return {"pos": pos, "other": other, "corner": corner, "color": color}, index


def faces(positions, rgba):
    pos = positions.reshape(-1, 3).astype(np.float32)
    count = len(pos)
    color = np.empty((count, 4), dtype=np.float32)
    color[:] = rgba
    return {"pos": pos, "other": pos, "corner": np.zeros((count, 2), dtype=np.float32),
            "color": color}, np.arange(count, dtype=np.int32).reshape(-1, 3)


def mesh_parts(co, vsel, vhide, edges, esel, ehide, tris, tsel, theme):
    vis = ~vhide
    edge_vis = ~ehide
    parts = {}
    if tsel.any():
        parts["faces"] = faces(co[tris[tsel]], theme["face_select"])
    if edge_vis.any():
        chosen = edges[edge_vis]
        parts["edges"] = lines(co[chosen[:, 0]], co[chosen[:, 1]],
                               colors(esel[edge_vis], theme["edge_select"], theme["wire_edit"]))
    if vis.any():
        parts["verts"] = points(co[vis], colors(vsel[vis], theme["vertex_select"], theme["vertex"]))
    return parts


def hover_parts(element, rgba):
    pts = np.array(element["points"], dtype=np.float32).reshape(-1, 3)
    if element["kind"] == "VERT":
        return {"verts": points(pts[:1], np.array([rgba], dtype=np.float32))}
    if element["kind"] == "EDGE":
        return {"edges": lines(pts[:1], pts[1:2], np.array([rgba], dtype=np.float32))}
    ring = np.roll(pts, -1, axis=0)
    fan = np.stack([np.repeat(pts[:1], len(pts) - 2, axis=0), pts[1:-1], pts[2:]], axis=1)
    fill = (rgba[0], rgba[1], rgba[2], rgba[3] * 0.25)
    return {"edges": lines(pts, ring, np.repeat(np.array([rgba], dtype=np.float32), len(pts), 0)),
            "faces": faces(fan, fill)}
