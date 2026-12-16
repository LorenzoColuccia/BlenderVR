import math

from . import mathx

FIELDS = (("distance", "Distance", 0.8, 0.2, 3.0, 0.1),
          ("height", "Height", 0.5, -1.0, 2.0, 0.1))
HEADING = math.pi / 2.0
TOLERANCE = math.radians(2.0)
MIN_FLAT = 0.3
SETTLE = 0.3
TRIES = 3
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


def wrap(angle):
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def target(values):
    return (0.0, -values["distance"], values["height"])


class StartView:
    def __init__(self, navigator, values):
        self.navigator = navigator
        self.values = values
        self.angle = 0.0
        self.tries = 0
        self.due = None
        self.before = None

    def apply(self):
        self.angle = 0.0
        self.tries = TRIES
        self.due = None
        self.before = None
        self.navigator.set_base(target(self.values()), 0.0)

    def stop(self):
        self.tries = 0

    def turn(self, angle, now):
        self.angle = angle
        self.due = now + SETTLE
        self.navigator.set_base(target(self.values()), angle)

    def update(self, frame):
        if self.tries <= 0:
            return
        if self.due is None:
            self.due = frame.t + SETTLE
        forward = mathx.pose_forward(frame.head)
        if frame.t < self.due or math.hypot(forward[0], forward[1]) < MIN_FLAT:
            return
        error = wrap(HEADING - math.atan2(forward[1], forward[0]))
        if self.before is not None and abs(error) > abs(self.before[1]) + TOLERANCE:
            self.turn(self.before[0], frame.t)
            self.tries = 0
        elif abs(error) <= TOLERANCE:
            self.tries = 0
        else:
            self.before = (self.angle, error)
            self.tries -= 1
            self.turn(wrap(self.angle + error), frame.t)
