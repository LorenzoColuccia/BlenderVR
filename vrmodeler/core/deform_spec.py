DISTANCE_MIN = 0.1
DISTANCE_MAX = 0.8
STRENGTH_MIN = 0.05
STRENGTH_MAX = 1.0
FALLOFFS = (("smooth", "Smooth"), ("linear", "Linear"), ("sharp", "Sharp"), ("round", "Round"),
            ("flat", "Flat"))
FALLOFF_KEYS = tuple(key for key, _ in FALLOFFS)
PROPS = ("distance", "strength")
LIMITS = {"distance": (DISTANCE_MIN, DISTANCE_MAX), "strength": (STRENGTH_MIN, STRENGTH_MAX)}


def clamp(prop, value):
    low, high = LIMITS[prop]
    return min(high, max(low, value))


def to_unit(prop, value):
    low, high = LIMITS[prop]
    return (clamp(prop, value) - low) / (high - low)


def from_unit(prop, unit):
    low, high = LIMITS[prop]
    return round(low + min(1.0, max(0.0, unit)) * (high - low), 2)


def text(prop, value):
    if prop == "distance":
        return f"Distance {value * 100.0:.0f} cm"
    return f"Strength {value:.2f}"


def next_falloff(kind):
    if kind not in FALLOFF_KEYS:
        return FALLOFF_KEYS[0]
    return FALLOFF_KEYS[(FALLOFF_KEYS.index(kind) + 1) % len(FALLOFF_KEYS)]


def falloff_text(kind):
    return "Falloff " + dict(FALLOFFS).get(kind, "Smooth")
