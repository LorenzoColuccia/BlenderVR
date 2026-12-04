import math

from .voxel import faces_text, length_text

METHODS = (("CONSTANT", "Constant"), ("BRUSH", "Brush"))
EDGE_MIN = 0.0005
EDGE_MAX = 0.1
PERCENT_MIN = 0.5
PERCENT_MAX = 100.0
HINT = "While on: Deform, Knife, Shape, Bool and Fill are off"


def log_unit(value, low, high):
    value = min(high, max(low, value))
    return math.log(value / low) / math.log(high / low)


def log_value(unit, low, high):
    return low * (high / low) ** min(1.0, max(0.0, unit))


def edge_unit(edge):
    return log_unit(edge, EDGE_MIN, EDGE_MAX)


def unit_edge(unit):
    return log_value(unit, EDGE_MIN, EDGE_MAX)


def percent_unit(percent):
    return log_unit(percent, PERCENT_MIN, PERCENT_MAX)


def unit_percent(unit):
    return log_value(unit, PERCENT_MIN, PERCENT_MAX)


def edge_label(edge, faces):
    text = f"Edge {length_text(edge)}"
    return text if faces is None else f"{text}  ~{faces_text(faces)} faces"


def percent_label(percent):
    return f"Detail {percent:.0f}% of the brush"
