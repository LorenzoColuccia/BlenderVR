import numpy as np


def geometry(obj, triangles=None):
    mesh = obj.data
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    if triangles is None:
        mesh.calc_loop_triangles()
        triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", triangles)
        triangles = triangles.reshape(-1, 3)
    return positions.reshape(-1, 3), triangles


def projected_area(positions, triangles):
    if len(triangles) == 0:
        return 0.0
    first, second, third = (np.ascontiguousarray(triangles[:, i]) for i in range(3))
    first_edge, second_edge = [], []
    for axis in range(3):
        column = np.ascontiguousarray(positions[:, axis])
        base = column[first]
        first_edge.append(column[second] - base)
        second_edge.append(column[third] - base)
    total = 0.0
    for a, b in ((1, 2), (2, 0), (0, 1)):
        cross = first_edge[a] * second_edge[b] - first_edge[b] * second_edge[a]
        total += float(np.abs(cross).sum(dtype=np.float64))
    return total / 2.0
