import colorsys

PALETTE = ("#FFFFFF", "#9E9E9E", "#1A1A1A", "#D93636", "#F28C26", "#F2D933",
           "#4CB84C", "#33B8B8", "#3366D9", "#8C4CD9", "#F0C8A8", "#8C5A3C")
CHANNELS = (("color_h", "Hue"), ("color_s", "Sat"), ("color_v", "Val"))
CHANNEL_KEYS = tuple(key for key, _ in CHANNELS)
SAME = 0.004
GREY = (0.5, 0.5, 0.5)


def to_hex(rgb):
    return "#" + "".join(f"{round(min(1.0, max(0.0, c)) * 255):02X}" for c in rgb[:3])


def from_hex(text):
    try:
        return tuple(int(text[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    except (ValueError, TypeError):
        return GREY


def to_hsv(rgb):
    return colorsys.rgb_to_hsv(*rgb[:3])


def to_rgb(hsv):
    return colorsys.hsv_to_rgb(*hsv)


def close(a, b):
    return max(abs(x - y) for x, y in zip(a[:3], b[:3])) < SAME


def resolve(rgb, remembered):
    if remembered is not None and close(to_rgb(remembered), rgb):
        return tuple(remembered)
    found = to_hsv(rgb)
    if remembered is not None and found[1] < 1e-4:
        return (remembered[0], found[1], found[2])
    return found


def with_channel(hsv, index, unit):
    value = min(1.0, max(0.0, unit))
    return tuple(value if i == index else c for i, c in enumerate(hsv))


def label(index, hsv):
    if index == 0:
        return f"Hue {round(hsv[0] * 360.0)}"
    return f"{CHANNELS[index][1]} {round(hsv[index] * 100.0)}%"
