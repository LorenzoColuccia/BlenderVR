import gpu
from gpu_extras.batch import batch_for_shader

from ..core import blade, deform_lines, knife_lines, mirror_planes, overlay
from . import place_ghost


def colored(triangles, rgb, alpha):
    return ([point for point, _ in triangles],
            [(*rgb, weight * alpha) for _, weight in triangles])


def batches(view):
    out = []
    for shape in view.get("blades", ()):
        rgb = overlay.COLORS["blade_" + shape["state"]][:3]
        out.append(colored(blade.sheet_of(shape), rgb, blade.ALPHA[shape["state"]]))
    for item in view.get("knives", ()):
        triangles = knife_lines.beam_triangles(item)
        if triangles and knife_lines.ALPHA[item["state"]] > 0.0:
            out.append(colored(triangles, knife_lines.BEAM_RGB, knife_lines.ALPHA[item["state"]]))
    for item in view.get("spheres", ()):
        out.append(colored(deform_lines.triangles(item), deform_lines.BALL_RGB[item["state"]],
                           deform_lines.ALPHA[item["state"]]))
    for item in view.get("balls", ()):
        out.append(colored(deform_lines.triangles(item), item["rgb"], deform_lines.SOFT_ALPHA))
    out += [found for found in map(place_ghost.batch, view.get("places", ())) if found[0]]
    for item in view.get("mirror_planes", ()):
        out += [colored(triangles, rgb, alpha) for rgb, alpha, triangles in mirror_planes.planes(item)]
    return out


def draw(view):
    found = batches(view)
    if not found:
        return
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    gpu.state.depth_mask_set(False)
    gpu.state.depth_test_set("LESS_EQUAL")
    for positions, colors in found:
        batch = batch_for_shader(shader, "TRIS", {"pos": positions, "color": colors})
        shader.bind()
        batch.draw(shader)
