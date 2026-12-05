import os

import bpy
from mathutils import Matrix, Quaternion, Vector

THICKNESS = 0.002
LAST = {"folder": None}


def is_image(obj):
    return obj is not None and obj.type == "EMPTY" and obj.empty_display_type == "IMAGE"


def aspect(image):
    width, height = (image.size[0], image.size[1]) if image is not None else (0, 0)
    if width <= 0 or height <= 0:
        return 1.0, 1.0
    return (1.0, height / width) if width >= height else (width / height, 1.0)


def extent(obj):
    ax, ay = aspect(obj.data)
    size = obj.empty_display_size
    x0 = obj.empty_image_offset[0] * ax * size
    y0 = obj.empty_image_offset[1] * ay * size
    return x0, y0, x0 + ax * size, y0 + ay * size


def corners(obj):
    x0, y0, x1, y1 = extent(obj)
    world = obj.matrix_world
    return [tuple(world @ Vector(c)) for c in ((x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0),
                                                (x0, y1, 0.0))]


def box(obj):
    x0, y0, x1, y1 = extent(obj)
    t = THICKNESS / 2.0
    world = obj.matrix_world
    local = [(x0, y0, -t), (x0, y0, t), (x0, y1, t), (x0, y1, -t), (x1, y0, -t), (x1, y0, t),
             (x1, y1, t), (x1, y1, -t)]
    return [tuple(world @ Vector(c)) for c in local]


def distance(obj, point):
    x0, y0, x1, y1 = extent(obj)
    world = obj.matrix_world
    local = world.inverted_safe() @ Vector(point)
    clamped = Vector((min(max(local.x, x0), x1), min(max(local.y, y0), y1), 0.0))
    return max(0.0, (world @ clamped - Vector(point)).length - THICKNESS / 2.0)


def ray(obj, origin, direction):
    inverse = obj.matrix_world.inverted_safe()
    start = inverse @ Vector(origin)
    heading = inverse.to_3x3() @ Vector(direction)
    if abs(heading.z) < 1e-9:
        return None
    t = -start.z / heading.z
    if t < 0.0:
        return None
    hit = start + heading * t
    x0, y0, x1, y1 = extent(obj)
    if not (x0 <= hit.x <= x1 and y0 <= hit.y <= y1):
        return None
    return (obj.matrix_world @ hit - Vector(origin)).length


def visible(layer=None):
    layer = layer or bpy.context.view_layer
    return [o for o in layer.objects if is_image(o) and o.visible_get(view_layer=layer)]


def add_image(path, location, rotation, size):
    try:
        image = bpy.data.images.load(path, check_existing=True)
    except RuntimeError:
        return None
    image.size[0]
    obj = bpy.data.objects.new(os.path.splitext(os.path.basename(path))[0], None)
    obj.empty_display_type = "IMAGE"
    obj.data = image
    obj.empty_display_size = size
    obj.empty_image_offset = (-0.5, -0.5)
    obj.matrix_world = Matrix.LocRotScale(Vector(location), Quaternion(rotation), None)
    bpy.context.view_layer.active_layer_collection.collection.objects.link(obj)
    LAST["folder"] = os.path.dirname(path)
    return obj.name


def start_folder():
    if LAST["folder"] and os.path.isdir(LAST["folder"]):
        return LAST["folder"]
    home = os.path.expanduser("~")
    pictures = os.path.join(home, "Pictures")
    return pictures if os.path.isdir(pictures) else home
