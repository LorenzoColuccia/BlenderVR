import math

SIZES = (("off", "Off"), ("small", "Small"), ("medium", "Medium"), ("large", "Large"))
SIZE_KEYS = tuple(key for key, _ in SIZES)
FACTORS = {"small": 1.5, "medium": 2.5, "large": 4.0}
STATES = ("ready", "active")
MARGIN = 1.6
RADIUS_TOLERANCE = 0.05
MOVE_INTERVAL = 0.06
CHANGE_INTERVAL = 0.25
MAX_EDGES = 40000
MAX_VERTICES = 600000


def clean(value):
    return value if value in SIZE_KEYS else SIZE_KEYS[0]


def next_size(size):
    return SIZE_KEYS[(SIZE_KEYS.index(clean(size)) + 1) % len(SIZE_KEYS)]


def radius(brush_radius, size):
    if isinstance(brush_radius, bool) or not isinstance(brush_radius, (int, float)):
        return 0.0
    if not math.isfinite(brush_radius):
        return 0.0
    return FACTORS.get(size, 0.0) * max(0.0, float(brush_radius))


def targets(view):
    size = clean(view.get("lens"))
    found = []
    for brush in view.get("brushes", ()):
        wanted = radius(brush.get("radius"), size)
        if brush.get("state") in STATES and wanted > 0.0:
            found.append({"side": brush["side"], "center": tuple(brush["center"]),
                          "radius": wanted, "state": brush["state"]})
    return found


def covers(zone, center, wanted):
    return math.dist(center, zone["center"]) + min(wanted, zone["effective"]) <= zone["reach"]


def stale(zone, key, version, center, wanted, now):
    if zone is None or zone["key"] != key:
        return True
    if abs(wanted - zone["wanted"]) > RADIUS_TOLERANCE * zone["wanted"]:
        return True
    waited = now - zone["time"]
    if not covers(zone, center, wanted):
        return waited >= MOVE_INTERVAL
    return zone["version"] != version and waited >= CHANGE_INTERVAL


def label(size):
    return dict(SIZES).get(size, "Off")
