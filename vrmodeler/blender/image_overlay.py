import gpu
from gpu_extras.batch import batch_for_shader

from . import images
from .index import INDEX

COORDS = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0), (1.0, 1.0), (0.0, 1.0))
STATE = {"failed": {}}


def opacity(obj):
    return obj.color[3] if obj.use_empty_image_alpha else 1.0


def draw_one(shader, obj):
    image = obj.data
    if image is None or image.name in STATE["failed"]:
        return
    try:
        texture = gpu.texture.from_image(image)
    except Exception as error:
        STATE["failed"][image.name] = str(error) or type(error).__name__
        return
    a, b, c, d = images.corners(obj)
    batch = batch_for_shader(shader, "TRIS", {"pos": (a, b, c, a, c, d), "texCoord": COORDS})
    shader.bind()
    shader.uniform_sampler("image", texture)
    shader.uniform_float("color", (1.0, 1.0, 1.0, opacity(obj)))
    batch.draw(shader)


def draw(view, region):
    if region != "XR":
        return
    found = INDEX.pictures()
    if not found:
        return
    shader = gpu.shader.from_builtin("IMAGE_COLOR_SCENE_LINEAR_TO_REC709_SRGB")
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    gpu.state.face_culling_set("NONE")
    for obj in found:
        draw_one(shader, obj)
    gpu.state.depth_mask_set(False)
