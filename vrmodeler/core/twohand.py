from dataclasses import dataclass, field

from . import mathx

MIN_SPAN = 0.02
MIN_RATIO = 0.01
MAX_RATIO = 100.0


@dataclass
class Pair:
    holder: str
    helper: str
    a0: tuple
    b0: tuple
    items: list = field(default_factory=list)
    ratio: float = 1.0


def pair_transform(a0, b0, a, b):
    span0 = mathx.distance(a0, b0)
    span = mathx.distance(a, b)
    ratio = span / span0 if span0 > MIN_SPAN else 1.0
    ratio = min(max(ratio, MIN_RATIO), MAX_RATIO)
    rot = mathx.IDENTITY_Q
    if span0 > MIN_SPAN and span > MIN_SPAN:
        rot = mathx.q_between(mathx.sub(b0, a0), mathx.sub(b, a))
    return (mathx.lerp(a0, b0, 0.5), mathx.lerp(a, b, 0.5), rot, ratio)


def apply(transform, loc, rot, scale):
    mid0, mid, turn, ratio = transform
    offset = mathx.q_rotate(turn, mathx.mul(mathx.sub(loc, mid0), ratio))
    new_rot = mathx.q_normalize(mathx.q_mul(turn, rot))
    return (mathx.add(mid, offset), new_rot, mathx.mul(scale, ratio))
