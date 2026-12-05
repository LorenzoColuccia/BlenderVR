import numpy as np

from .deform_geo import falloff, inside, turned

MIN_WEIGHT = 1e-3


def start(points, centre, size, strength, kind, signs, mask, hidden):
    return {"points": points, "centre": centre, "size": size, "strength": strength, "kind": kind,
            "signs": signs, "mask": mask, "hidden": hidden,
            "touched": np.zeros(len(points), dtype=bool)}


def parts(flow):
    found = []
    for sign in flow["signs"]:
        index, distance = inside(flow["points"], flow["centre"] * sign, flow["size"])
        weight = flow["strength"] * falloff(distance, flow["size"], flow["kind"])
        if flow["mask"] is not None:
            weight = weight * (1.0 - flow["mask"][index])
        if flow["hidden"] is not None:
            weight = np.where(flow["hidden"][index], 0.0, weight)
        keep = weight > MIN_WEIGHT
        if keep.any():
            found.append((index[keep], weight[keep].astype(np.float32), sign))
    return found


def step(flow, centre, spin):
    points = flow["points"]
    delta = centre - flow["centre"]
    size = float(np.linalg.norm(spin))
    shifts = []
    for index, weight, sign in parts(flow):
        shift = weight[:, None] * (delta * sign)
        if size > 1e-9:
            rel = points[index] - flow["centre"] * sign
            shift = shift + turned(rel, weight * size, float(np.prod(sign)) * sign * spin) - rel
        shifts.append((index, shift))
    for index, shift in shifts:
        np.add.at(points, index, shift)
        flow["touched"][index] = True
    flow["centre"] = centre
    return len(shifts) > 0
