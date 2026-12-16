import math
from dataclasses import dataclass

from . import mathx

EYE_MIN = 0.2
EYE_RATIO = 3.0


@dataclass(frozen=True)
class Touch:
    point: tuple
    normal: tuple
    footprint: float


def footprint(radius, gap):
    if not gap < radius:
        return 0.0
    return math.sqrt(radius * radius - gap * gap)


def probe(scene, center, radius, floor):
    found = scene.sculpt_touch(center, radius)
    if found is None:
        return None
    point, normal, gap = found
    size = footprint(radius, gap)
    if size < floor:
        return None
    return Touch(tuple(point), tuple(normal), size)


def eye(touch):
    height = max(EYE_MIN, touch.footprint * EYE_RATIO)
    return mathx.add(touch.point, mathx.mul(touch.normal, height))
