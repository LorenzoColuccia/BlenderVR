import blf
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Quaternion

FONT = 0
FONT_PX = 48
TEXT_FIT = 0.92
TEXT_PAD = 0.004


def pose_matrix(pose):
    origin, rot, scale = pose
    return (Matrix.Translation(origin) @ Quaternion(rot).to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4))


def quad(rect, z):
    x0, y0, x1, y1 = rect
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y0, z), (x1, y1, z), (x0, y1, z)]


def flat(rect):
    return [(x, y) for x, y, _ in quad(rect, 0.0)]


def colored(matrix, shapes):
    pos, col = [], []
    for tris, color in shapes:
        pos += [(x, y, 0.0) for x, y in tris]
        col += [color] * len(tris)
    if not pos:
        return
    gpu.state.blend_set("ALPHA")
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": pos, "color": col})
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(matrix)
    shader.bind()
    batch.draw(shader)
    gpu.matrix.pop()


def fill(matrix, rects):
    colored(matrix, [(flat(rect), color) for rect, color, _ in rects])


def text_width(label, height):
    blf.size(FONT, FONT_PX)
    return blf.dimensions(FONT, label)[0] * height / FONT_PX


def text(matrix, label, rect, color, height, align="center"):
    blf.size(FONT, FONT_PX)
    width, _ = blf.dimensions(FONT, label)
    if width <= 0.0:
        return
    k = height / FONT_PX
    limit = (rect[2] - rect[0]) * TEXT_FIT
    if width * k > limit:
        k = limit / width
    if align == "left":
        x = rect[0] + TEXT_PAD
    elif align == "right":
        x = rect[2] - TEXT_PAD - width * k
    else:
        x = (rect[0] + rect[2]) / 2.0 - width * k / 2.0
    y = (rect[1] + rect[3]) / 2.0 - FONT_PX * k * 0.35
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(matrix @ Matrix.Translation((x, y, 0.0)) @ Matrix.Scale(k, 4))
    blf.color(FONT, *color)
    blf.position(FONT, 0.0, 0.0, 0.0)
    blf.draw(FONT, label)
    gpu.matrix.pop()


def image(matrix, rect, texture):
    gpu.state.blend_set("ALPHA")
    shader = gpu.shader.from_builtin("IMAGE")
    coords = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    batch = batch_for_shader(shader, "TRIS", {"pos": quad(rect, 0.0), "texCoord": coords})
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(matrix)
    shader.bind()
    shader.uniform_sampler("image", texture)
    batch.draw(shader)
    gpu.matrix.pop()


def fit(rect, points):
    x0, y0, x1, y1 = rect
    return [(x0 + u * (x1 - x0), y0 + v * (y1 - y0)) for u, v in points]


def square(rect, factor):
    x0, y0, x1, y1 = rect
    size = min(x1 - x0, y1 - y0) * factor
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    return (cx - size / 2.0, cy - size / 2.0, cx + size / 2.0, cy + size / 2.0)


def draw_tool(matrix, rect, shape):
    points, colors = shape
    pos = [(x, y, 0.0) for x, y in fit(rect, points)]
    gpu.state.blend_set("ALPHA")
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": pos, "color": colors})
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(matrix)
    shader.bind()
    batch.draw(shader)
    gpu.matrix.pop()
