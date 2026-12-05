import math

MIN = 0.1
MAX = 0.8
STEP = 0.05
DEFAULT = 0.3


def clean(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return DEFAULT
    return round(min(MAX, max(MIN, float(value))), 6)


def nudge(value, direction):
    count = round(clean(value) / STEP) + (1 if direction > 0 else -1)
    return clean(count * STEP)


def text(value):
    return f"{value * 100.0:.0f} cm"
