from . import mathx
from .mirror_planes import AXIS_RGB

NAMES = ("x", "y", "z")
DIRECTIONS = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
ROPE = (1.0, 0.85, 0.2)
LOCKED, FREE, OFF = 1.0, 0.8, 0.25


def alpha(axis, name):
    if axis == name:
        return LOCKED
    return FREE if axis == "free" else OFF


def segments(item):
    out = []
    pivot, reach = item["pivot"], item["length"]
    for index, name in enumerate(NAMES):
        weight = alpha(item["axis"], name)
        direction = mathx.mul(DIRECTIONS[index], reach * (2.0 if weight == LOCKED else 1.0))
        ends = [mathx.sub(pivot, direction), mathx.add(pivot, direction)]
        out.append((AXIS_RGB[index] + (weight,), ends, False))
    if item["active"] and item.get("hand") is not None:
        out.append((ROPE + (0.9,), [pivot, item["hand"]], False))
    return out
