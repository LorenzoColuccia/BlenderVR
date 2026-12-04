MAX_RULERS = 8
MIN_LENGTH = 0.002
FREE_REACH = 0.3
HINT = "Trigger at one end, drag, release at the other"


def length_text(meters):
    cm = meters * 100.0
    return f"{cm:.1f} cm" if round(cm, 1) < 100.0 else f"{meters:.2f} m"
