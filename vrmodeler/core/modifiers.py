import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Param:
    prop: str
    label: str
    kind: str
    low: float = 0.0
    high: float = 1.0
    log: bool = False


AXES = tuple(Param(f"use_axis:{i}", axis, "axis") for i, axis in enumerate("XYZ"))
SPEC = {
    "SUBSURF": ("Subdivision", (Param("levels", "Levels", "int", 0, 6),)),
    "MIRROR": ("Mirror", AXES),
    "SOLIDIFY": ("Solidify", (Param("thickness", "Thickness", "float", -0.2, 0.2),)),
    "BEVEL": ("Bevel", (Param("width", "Width", "float", 0.0005, 0.2, True),
                        Param("segments", "Segments", "int", 1, 8))),
    "ARRAY": ("Array", (Param("count", "Count", "int", 1, 20),)),
    "REMESH": ("Remesh", (Param("voxel_size", "Voxel size", "float", 0.002, 0.2, True),)),
    "DECIMATE": ("Decimate", (Param("ratio", "Ratio", "float", 0.01, 1.0),)),
    "SMOOTH": ("Smooth", (Param("factor", "Factor", "float", 0.0, 2.0),
                          Param("iterations", "Repeat", "int", 0, 30))),
    "WELD": ("Weld", (Param("merge_threshold", "Distance", "float", 0.0001, 0.1, True),)),
    "WIREFRAME": ("Wireframe", (Param("thickness", "Thickness", "float", 0.001, 0.1, True),)),
    "DISPLACE": ("Displace", (Param("strength", "Strength", "float", -1.0, 1.0),)),
    "TRIANGULATE": ("Triangulate", ()),
}
ORDER = ("SUBSURF", "MIRROR", "SOLIDIFY", "BEVEL", "ARRAY", "REMESH", "DECIMATE", "SMOOTH",
         "WELD", "WIREFRAME", "DISPLACE", "TRIANGULATE")
DEFAULTS = {"REMESH": {"mode": "VOXEL", "voxel_size": 0.02}, "SUBSURF": {"levels": 2}}


def label(kind):
    return SPEC.get(kind, (kind.title(), ()))[0]


def params(kind):
    return SPEC.get(kind, ("", ()))[1]


def to_unit(param, value):
    if param.kind == "axis":
        return 1.0 if value else 0.0
    value = min(param.high, max(param.low, float(value)))
    if param.log:
        return math.log(value / param.low) / math.log(param.high / param.low)
    return (value - param.low) / (param.high - param.low)


def from_unit(param, unit):
    unit = min(1.0, max(0.0, unit))
    if param.log:
        value = param.low * (param.high / param.low) ** unit
    else:
        value = param.low + (param.high - param.low) * unit
    return int(round(value)) if param.kind == "int" else value


def text(param, value):
    if param.kind == "int":
        return f"{param.label} {int(value)}"
    if param.log or abs(param.high - param.low) < 1.0:
        return f"{param.label} {value * 100.0:.2f} cm" if param.log else f"{param.label} {value:.3f}"
    return f"{param.label} {value:.2f}"
