import blf
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Quaternion

from ..core import panel

FONT = 0
FONT_PX = 48
TEXT_HEIGHT = 0.45
TEXT_FIT = 0.92
LIFT = 0.0005
BADGE_HEIGHT = 0.012
COLORS = {
    "panel": (0.07, 0.07, 0.09, 0.88),
    "button": (0.2, 0.2, 0.24, 0.95),
    "hover": (0.32, 0.32, 0.4, 1.0),
    "on": (0.22, 0.42, 0.8, 1.0),
    "disabled": (0.13, 0.13, 0.15, 0.7),
    "fill": (0.25, 0.5, 0.9, 1.0),
    "text": (1.0, 1.0, 1.0, 0.95),
    "dim": (1.0, 1.0, 1.0, 0.4),
    "badge": (0.07, 0.07, 0.09, 0.7),
}


def pose_matrix(pose):
    origin, rot, scale = pose
    return (Matrix.Translation(origin) @ Quaternion(rot).to_matrix().to_4x4()
            @ Matrix.Scale(scale, 4))


def quad(rect, z):
    x0, y0, x1, y1 = rect
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y0, z), (x1, y1, z), (x0, y1, z)]


def fill(matrix, rects):
    if not rects:
        return
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(matrix)
    shader.bind()
    for rect, color, z in rects:
        batch = batch_for_shader(shader, "TRIS", {"pos": quad(rect, z)})
        shader.uniform_float("color", color)
        batch.draw(shader)
    gpu.matrix.pop()


def text(matrix, label, rect, color, height):
    blf.size(FONT, FONT_PX)
    width, _ = blf.dimensions(FONT, label)
    if width <= 0.0:
        return
    k = height / FONT_PX
    limit = (rect[2] - rect[0]) * TEXT_FIT
    if width * k > limit:
        k = limit / width
    x = (rect[0] + rect[2]) / 2.0 - width * k / 2.0
    y = (rect[1] + rect[3]) / 2.0 - FONT_PX * k * 0.35
    gpu.matrix.push()
    gpu.matrix.multiply_matrix(matrix @ Matrix.Translation((x, y, 3.0 * LIFT)) @ Matrix.Scale(k, 4))
    blf.color(FONT, *color)
    blf.position(FONT, 0.0, 0.0, 0.0)
    blf.draw(FONT, label)
    gpu.matrix.pop()


def item_rects(item, hover):
    if item.kind == "label":
        return []
    if not item.enabled:
        return [(item.rect, COLORS["disabled"], LIFT)]
    base = COLORS["on"] if item.on else COLORS["hover"] if item.key == hover else COLORS["button"]
    rects = [(item.rect, base, LIFT)]
    if item.kind == "slider":
        x0, y0, x1, y1 = item.rect
        rects.append(((x0, y0, x0 + (x1 - x0) * item.value, y1), COLORS["fill"], 2.0 * LIFT))
    return rects


def draw_panel(data):
    matrix = pose_matrix(data["pose"])
    width = panel.WIDTH / 2.0
    rects = [((-width, -data["height"], width, 0.0), COLORS["panel"], 0.0)]
    for item in data["items"]:
        rects.extend(item_rects(item, data["hover"]))
    fill(matrix, rects)
    for item in data["items"]:
        height = (item.rect[3] - item.rect[1]) * TEXT_HEIGHT * (1.4 if item.key == "title" else 1.0)
        color = COLORS["text"] if item.enabled else COLORS["dim"]
        text(matrix, item.label, item.rect, color, height)


def draw_badge(data):
    matrix = pose_matrix(data["pose"])
    blf.size(FONT, FONT_PX)
    width = blf.dimensions(FONT, data["text"])[0] * BADGE_HEIGHT / FONT_PX
    rect = (-width / 2.0 - 0.004, -BADGE_HEIGHT, width / 2.0 + 0.004, BADGE_HEIGHT * 0.6)
    fill(matrix, [(rect, COLORS["badge"], 0.0)])
    text(matrix, data["text"], rect, COLORS["text"], BADGE_HEIGHT)
