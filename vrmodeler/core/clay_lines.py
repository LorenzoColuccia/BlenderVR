from . import shapes
from .toolstate import SHAPE_SIGNS

RGB = {"add": (0.35, 1.0, 0.5), "subtract": (1.0, 0.4, 0.3)}
ALPHA = {"ready": 0.22, "active": 0.3}
PREVIEW_POINTS = 80


def rgb(item):
    return RGB[item["sign"] if item["sign"] in SHAPE_SIGNS else SHAPE_SIGNS[0]]


def alpha(item):
    return ALPHA.get(item.get("state"), ALPHA["ready"])


def sample(points):
    step = max(1, -(-len(points) // PREVIEW_POINTS))
    return points[::step] + ([points[-1]] if (len(points) - 1) % step else [])


def triangles(item):
    points = sample(list(item.get("points") or ())) or [item["center"]]
    mesh = shapes.build(item["kind"], points, item["right"], item["up"], item["radius"])
    vertices = mesh["vertices"]
    out = []
    for face in mesh["faces"]:
        for i in range(1, len(face) - 1):
            out += [(vertices[face[0]], 1.0), (vertices[face[i]], 1.0), (vertices[face[i + 1]], 1.0)]
    return out
