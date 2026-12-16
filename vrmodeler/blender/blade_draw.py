import gpu
from gpu_extras.batch import batch_for_shader

from ..core import (
    blade,
    clay_lines,
    controller_model,
    deform_lines,
    knife_lines,
    mirror_planes,
    overlay,
)
from ..core.inputs import HANDS
from . import clay_draw, place_ghost

CACHE = {}


def colored(triangles, rgb, alpha):
    return ([point for point, _ in triangles],
            [(*rgb, weight * alpha) for _, weight in triangles])


def batches(view):
    out = [found for found in map(clay_draw.batch, view.get("volumes", ())) if len(found[0])]
    if not view.get("volumes"):
        clay_draw.CACHE.clear()
    for shape in view.get("blades", ()):
        rgb = overlay.COLORS["blade_" + shape["state"]][:3]
        out.append(colored(blade.sheet_of(shape), rgb, blade.ALPHA[shape["state"]]))
    for item in view.get("knives", ()):
        triangles = knife_lines.beam_triangles(item)
        if triangles and knife_lines.ALPHA[item["state"]] > 0.0:
            out.append(colored(triangles, knife_lines.BEAM_RGB, knife_lines.ALPHA[item["state"]]))
    growing = bool(view.get("volumes"))
    for item in view.get("shapes", ()):
        if not (growing and item["state"] == "active"):
            out.append(colored(clay_lines.triangles(item), clay_lines.rgb(item), clay_lines.alpha(item)))
    for item in view.get("spheres", ()):
        out.append(colored(deform_lines.triangles(item), deform_lines.BALL_RGB[item["state"]],
                           deform_lines.ALPHA[item["state"]]))
    for item in view.get("balls", ()):
        out.append(colored(deform_lines.triangles(item), item["rgb"], deform_lines.SOFT_ALPHA))
    out += [found for found in map(place_ghost.batch, view.get("places", ())) if found[0]]
    for item in view.get("mirror_planes", ()):
        out += [colored(triangles, rgb, alpha) for rgb, alpha, triangles in mirror_planes.planes(item)]
    return out + controllers(view.get("frame"))


def controllers(frame):
    if frame is None:
        return []
    return [controller_model.batch(frame.hand(side), side, frame.scale())
            for side in HANDS if frame.hand(side).active]


def build(shader, positions, colors, key):
    if key is not None and CACHE.get("key") == key:
        return CACHE["batch"]
    batch = batch_for_shader(shader, "TRIS", {"pos": positions, "color": colors})
    if key is not None:
        CACHE.update(key=key, batch=batch)
    return batch


def draw(view):
    found = batches(view)
    if not any(len(item) > 3 for item in found):
        CACHE.clear()
    if not found:
        return
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    gpu.state.depth_test_set("LESS_EQUAL")
    for positions, colors, *solid in found:
        gpu.state.depth_mask_set(bool(solid and solid[0]))
        batch = build(shader, positions, colors, solid[1] if len(solid) > 1 else None)
        shader.bind()
        batch.draw(shader)
    gpu.state.depth_mask_set(False)
