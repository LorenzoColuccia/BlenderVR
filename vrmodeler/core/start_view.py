import math

FIELDS = (("distance", "Distance", 0.8, 0.2, 3.0, 0.1),
          ("height", "Height", 0.5, -1.0, 2.0, 0.1))
NAMES = tuple(field[0] for field in FIELDS)
LABELS = {field[0]: field[1] for field in FIELDS}
DEFAULTS = {field[0]: field[2] for field in FIELDS}
LIMITS = {field[0]: (field[3], field[4], field[5]) for field in FIELDS}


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


def text(value):
    return f"{value * 100.0:.0f} cm"


def target(values):
    return (0.0, -values["distance"], values["height"])


class StartView:
    def __init__(self, navigator, values):
        self.navigator = navigator
        self.values = values

    def apply(self):
        self.navigator.set_base(target(self.values()), 0.0)
