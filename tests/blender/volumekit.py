import numpy as np

from vrmodeler.blender import clay_volume

RIGHT = (1.0, 0.0, 0.0)
UP = (0.0, 1.0, 0.0)


def stroke(kind, radius, points, pump=True):
    volume = clay_volume.ClayVolume(kind, radius, RIGHT, UP)
    for point in points:
        volume.grow(point)
        if pump:
            volume.pump(point)
    volume.settle()
    return volume


def line(count, step, y=0.0, z=0.0):
    return [(i * step, y, z) for i in range(count)]


def edge_uses(shape):
    faces = shape["faces"]
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    return np.unique(edges, axis=0, return_counts=True)[1]


def enclosed(shape):
    vertices, faces = shape["vertices"], shape["faces"]
    a, b, c = vertices[faces[:, 0]], vertices[faces[:, 1]], vertices[faces[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def tris(volume):
    return sorted(map(tuple, np.round(volume.surface()[0], 7).tolist()))
