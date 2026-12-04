from . import mathx

COLORS = {"live": (1.0, 0.85, 0.2, 1.0), "done": (0.9, 0.97, 1.0, 1.0),
          "surface": (0.55, 0.95, 1.0, 1.0), "free": (0.75, 0.75, 0.75, 0.8)}
SIZE = 0.006
TIP_SIZE = 1.5


def cross(point, size):
    coords = []
    for axis in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
        offset = mathx.mul(axis, size)
        coords += [mathx.sub(point, offset), mathx.add(point, offset)]
    return coords


def lines(item):
    size = SIZE * item["scale"]
    return [item["a"], item["b"]] + cross(item["a"], size) + cross(item["b"], size)


def tip_lines(item):
    return cross(item["point"], SIZE * item["scale"] * TIP_SIZE)
