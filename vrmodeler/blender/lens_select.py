import numpy as np

CORNERS = np.array(((0.0, -1.0), (0.0, 1.0), (1.0, -1.0), (1.0, 1.0)), dtype=np.float32)
ORDER = np.array((0, 1, 2, 2, 1, 3), dtype=np.int32)
READ_ERRORS = (AttributeError, RuntimeError, TypeError, ValueError)


def point_positions(mesh):
    count = len(mesh.vertices)
    flat = np.empty(count * 3, dtype=np.float32)
    attribute = mesh.attributes.get("position")
    try:
        if attribute is None or attribute.domain != "POINT" or len(attribute.data) != count:
            raise ValueError("no position attribute")
        attribute.data.foreach_get("vector", flat)
    except READ_ERRORS:
        mesh.vertices.foreach_get("co", flat)
    return flat.reshape(-1, 3)


def edge_pairs(mesh):
    count = len(mesh.edges)
    flat = np.empty(count * 2, dtype=np.int32)
    attribute = mesh.attributes.get(".edge_verts")
    try:
        if attribute is None or attribute.domain != "EDGE" or len(attribute.data) != count:
            raise ValueError("no edge attribute")
        attribute.data.foreach_get("value", flat)
    except READ_ERRORS:
        mesh.edges.foreach_get("vertices", flat)
    return flat.reshape(-1, 2)


def candidates(positions, center, reach):
    cx, cy, cz = (float(value) for value in center)
    box = ((np.abs(positions[:, 0] - cx) < reach) & (np.abs(positions[:, 1] - cy) < reach)
           & (np.abs(positions[:, 2] - cz) < reach))
    found = np.flatnonzero(box)
    delta = positions[found] - np.array((cx, cy, cz), dtype=np.float32)
    squared = np.einsum("ij,ij->i", delta, delta)
    keep = squared < reach * reach
    return found[keep], squared[keep]


def pick(positions, edges, center, reach, limit):
    if len(edges) == 0:
        return edges, reach
    close, squared = candidates(positions, center, reach)
    inside = np.zeros(len(positions), dtype=np.uint8)
    inside[close] = 1
    first, second = edges[:, 0], edges[:, 1]
    chosen = np.flatnonzero(np.take(inside, first) | np.take(inside, second))
    if len(chosen) <= limit:
        return edges[chosen], reach
    distance = np.full(len(positions), np.inf, dtype=np.float32)
    distance[close] = squared
    nearest = np.minimum(distance[first[chosen]], distance[second[chosen]])
    keep = np.argpartition(nearest, limit - 1)[:limit]
    return edges[chosen[keep]], float(np.sqrt(nearest[keep].max()))


def quads(positions, picked):
    count = len(picked)
    content = {"posA": np.repeat(positions[picked[:, 0]], 4, axis=0),
               "posB": np.repeat(positions[picked[:, 1]], 4, axis=0),
               "corner": np.tile(CORNERS, (count, 1))}
    base = (np.arange(count, dtype=np.int32) * 4)[:, None]
    return content, (base + ORDER).reshape(-1, 3)
