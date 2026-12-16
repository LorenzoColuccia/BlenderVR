import math

MIN = 0.002
MAX = 0.03
STEP = 0.001
DEFAULT = 0.006


def clean_cell(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return DEFAULT
    return round(min(MAX, max(MIN, float(value))), 6)


def clean(data):
    data = data if isinstance(data, dict) else {}
    return {"on": data.get("on") is True, "cell": clean_cell(data.get("cell"))}


def toggled(volume):
    return {**volume, "on": not volume["on"]}


def nudged(volume, direction):
    count = round(clean_cell(volume["cell"]) / STEP) + (1 if direction > 0 else -1)
    return {**volume, "cell": clean_cell(count * STEP)}


def text(value):
    return f"{value * 1000.0:.0f} mm"
