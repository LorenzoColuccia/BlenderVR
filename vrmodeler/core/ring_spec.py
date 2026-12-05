PALETTES = {
    "add": {"ready": (0.3, 1.0, 0.4), "active": (0.1, 1.0, 0.25)},
    "subtract": {"ready": (1.0, 0.4, 0.35), "active": (1.0, 0.15, 0.1)},
    "neutral": {"ready": (0.95, 0.95, 1.0), "active": (1.0, 0.85, 0.2)},
    "invert": {"ready": (0.55, 0.95, 1.0), "active": (0.3, 0.6, 1.0)},
}
STATES = ("ready", "active")
MIN_GLOW = 0.04
OTHER = {"add": "subtract", "subtract": "add"}


def kind(brush):
    sign = brush.get("sign")
    if sign is None:
        return "invert" if brush.get("invert") else "neutral"
    return OTHER[sign] if brush.get("invert") else sign


def glow(strength):
    if strength is None:
        return MIN_GLOW
    return min(1.0, max(MIN_GLOW, float(strength)))


def color(brush):
    return PALETTES[kind(brush)][brush["state"]] + (glow(brush.get("strength")),)


def mirrored(rgba):
    return tuple(rgba[:3]) + (-abs(rgba[3]),)
