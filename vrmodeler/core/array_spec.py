import math

LINEAR = "LINEAR"
CIRCULAR = "CIRCULAR"
MODES = ((LINEAR, "Linear"), (CIRCULAR, "Circular"))
AXES = ("X", "Y", "Z")
COUNT_MIN = 2
COUNT_MAX = 24
SPACING_MIN = 0.1
SPACING_MAX = 5.0
ANGLE_MIN = 15
ANGLE_MAX = 360
ANGLE_STEP = 5
RADIUS_FACTOR = 4.0
FULL = 360
DEFAULTS = {"mode": LINEAR, "count": 3, "spacing": 1.25, "angle": FULL, "radius": 0.0,
            "axis": 0, "sign": 1}
PROPS = ("count", "spacing", "angle", "radius")


def clamp(value, low, high):
    return min(high, max(low, value))


def clean(data, size=1.0):
    data = data if isinstance(data, dict) else {}
    out = dict(DEFAULTS)
    if data.get("mode") in dict(MODES):
        out["mode"] = data["mode"]
    out["count"] = int(clamp(round(_number(data.get("count"), out["count"])), COUNT_MIN, COUNT_MAX))
    out["spacing"] = clamp(_number(data.get("spacing"), out["spacing"]), SPACING_MIN, SPACING_MAX)
    angle = _number(data.get("angle"), out["angle"])
    out["angle"] = int(clamp(round(angle / ANGLE_STEP) * ANGLE_STEP, ANGLE_MIN, ANGLE_MAX))
    out["radius"] = clamp(_number(data.get("radius"), out["radius"]), 0.0, RADIUS_FACTOR * size)
    out["axis"] = data["axis"] if data.get("axis") in (0, 1, 2) else out["axis"]
    out["sign"] = -1 if data.get("sign") == -1 else 1
    return out


def _number(value, fallback):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return fallback
    return value


def to_unit(prop, value, size=1.0):
    if prop == "count":
        return (value - COUNT_MIN) / (COUNT_MAX - COUNT_MIN)
    if prop == "spacing":
        return (value - SPACING_MIN) / (SPACING_MAX - SPACING_MIN)
    if prop == "angle":
        return (value - ANGLE_MIN) / (ANGLE_MAX - ANGLE_MIN)
    return value / (RADIUS_FACTOR * max(size, 1e-6))


def from_unit(prop, unit, size=1.0):
    unit = clamp(unit, 0.0, 1.0)
    if prop == "count":
        return round(COUNT_MIN + unit * (COUNT_MAX - COUNT_MIN))
    if prop == "spacing":
        return round(SPACING_MIN + unit * (SPACING_MAX - SPACING_MIN), 2)
    if prop == "angle":
        raw = ANGLE_MIN + unit * (ANGLE_MAX - ANGLE_MIN)
        return int(clamp(round(raw / ANGLE_STEP) * ANGLE_STEP, ANGLE_MIN, ANGLE_MAX))
    return round(unit * RADIUS_FACTOR * size, 3)


def text(prop, value):
    if prop == "count":
        return f"Count {int(value)}"
    if prop == "spacing":
        return f"Spacing {value:.2f}x"
    if prop == "angle":
        return f"Angle {int(value)} deg"
    return f"Radius {value * 100.0:.1f} cm"


def step(count, angle):
    count = max(COUNT_MIN, int(count))
    gaps = count if angle >= FULL else count - 1
    return math.radians(angle) / gaps


def default_radius(size, count):
    ring = 0.75 * size / math.sin(math.pi / max(COUNT_MIN, int(count)))
    return min(RADIUS_FACTOR * size, ring)
