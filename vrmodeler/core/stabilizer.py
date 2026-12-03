import math

from . import mathx

MIN_LENGTH = 0.002
MAX_LENGTH = 0.08
DEFAULT_LENGTH = 0.02
OFF_UNIT = 0.05


def clean(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    if not math.isfinite(value) or value < MIN_LENGTH:
        return 0.0
    return min(MAX_LENGTH, float(value))


def length_unit(length):
    length = clean(length)
    if length == 0.0:
        return 0.0
    span = math.log(length / MIN_LENGTH) / math.log(MAX_LENGTH / MIN_LENGTH)
    return OFF_UNIT + (1.0 - OFF_UNIT) * span


def unit_length(unit):
    if not unit >= OFF_UNIT:
        return 0.0
    span = (min(1.0, unit) - OFF_UNIT) / (1.0 - OFF_UNIT)
    return MIN_LENGTH * (MAX_LENGTH / MIN_LENGTH) ** span


def label(length):
    if length <= 0.0:
        return "Stabilizer off"
    return f"Stabilizer {length * 100.0:.1f} cm"


class Rope:
    def __init__(self, point):
        self.point = point

    def follow(self, target, length):
        gap = mathx.sub(target, self.point)
        size = mathx.length(gap)
        length = max(0.0, length)
        if math.isfinite(size) and size > length:
            self.point = mathx.add(self.point, mathx.mul(gap, (size - length) / size))
        return self.point
