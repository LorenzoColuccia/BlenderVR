import math

from . import mathx

PANEL_IN_GRIP = mathx.q_from_axes((0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0))
REFERENCE_HEIGHT = 0.34
FIELDS = (("depth", "Depth", 0.10, -0.10, 0.30, 0.02),
          ("height", "Height", 0.0, -0.15, 0.20, 0.01),
          ("side", "Side", 0.0, -0.20, 0.20, 0.01),
          ("tilt", "Tilt", 0.0, -45.0, 45.0, 5.0),
          ("turn", "Turn", 0.0, -45.0, 45.0, 5.0),
          ("size", "Size", 1.0, 0.7, 1.3, 0.05),
          ("gaze", "Gaze angle", 30.0, 0.0, 60.0, 5.0))
NAMES = tuple(field[0] for field in FIELDS)
LABELS = {field[0]: field[1] for field in FIELDS}
DEFAULTS = {field[0]: field[2] for field in FIELDS}
LIMITS = {field[0]: (field[3], field[4], field[5]) for field in FIELDS}
FRONT_ABOVE = 0.10
BACK_BELOW = 0.0


def clean(data):
    values = dict(DEFAULTS)
    if isinstance(data, dict):
        for name in NAMES:
            number = data.get(name)
            if (isinstance(number, (int, float)) and not isinstance(number, bool)
                    and math.isfinite(number)):
                low, high, _ = LIMITS[name]
                values[name] = min(high, max(low, float(number)))
    return values


def nudge(values, name, direction):
    if name not in LIMITS:
        return
    low, high, step = LIMITS[name]
    count = round(values[name] / step) + (1 if direction > 0 else -1)
    values[name] = round(min(high, max(low, count * step)), 6)


def text(name, value):
    if name == "size":
        return f"{value * 100.0:.0f}%"
    if name in ("tilt", "turn"):
        return f"{value:+.0f} deg" if round(value) else "0 deg"
    if name == "gaze":
        return f"{value:.0f} deg" if round(value) else "off"
    return f"{value * 100.0:+.0f} cm" if round(value * 100.0) else "0 cm"


def mount(grip, values, scale):
    base = mathx.q_normalize(mathx.q_mul(grip[1], PANEL_IN_GRIP))
    offset = (values["side"], values["height"], -values["depth"])
    centre = mathx.add(grip[0], mathx.mul(mathx.q_rotate(base, offset), scale))
    lean = mathx.q_from_axis_angle((1.0, 0.0, 0.0), -math.radians(values["tilt"]))
    spin = mathx.q_from_axis_angle((0.0, 1.0, 0.0), math.radians(values["turn"]))
    rot = mathx.q_normalize(mathx.q_mul(mathx.q_mul(base, lean), spin))
    unit = scale * values["size"]
    lift = mathx.mul(mathx.q_rotate(rot, (0.0, REFERENCE_HEIGHT / 2.0, 0.0)), unit)
    return (mathx.add(centre, lift), rot, unit)


def centre(pose, height):
    origin, rot, unit = pose
    return mathx.add(origin, mathx.mul(mathx.q_rotate(rot, (0.0, -height / 2.0, 0.0)), unit))


def facing(pose, height, eye):
    to_eye = mathx.normalize(mathx.sub(eye, centre(pose, height)))
    return mathx.dot(mathx.q_rotate(pose[1], (0.0, 0.0, 1.0)), to_eye)


def front(was, value):
    return value > (BACK_BELOW if was else FRONT_ABOVE)
