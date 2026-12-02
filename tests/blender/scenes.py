import random

import bl
from bl import bpy
from mathutils import Euler, Vector
from vrmodeler.blender import images
from vrmodeler.blender.scene import box_distance

CUBE = [(-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
        (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)]
FACES = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def place(obj, rng, spread, scale_low=0.2, scale_high=2.0):
    obj.location = (rng.uniform(-spread, spread), rng.uniform(-spread, spread),
                    rng.uniform(-spread / 3, spread / 3))
    obj.rotation_euler = Euler((rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))
    obj.scale = (rng.uniform(scale_low, scale_high), rng.uniform(scale_low, scale_high),
                 rng.uniform(scale_low, scale_high))
    bpy.context.scene.collection.objects.link(obj)


def build_scene(count, seed, spread=10.0):
    bl.reset_scene()
    rng = random.Random(seed)
    mesh = bpy.data.meshes.new("shared")
    mesh.from_pydata(CUBE, [], FACES)
    for i in range(count):
        place(bpy.data.objects.new(f"Rand{i}", mesh), rng, spread)
    for i in range(3):
        picture = bpy.data.images.new(f"pic{i}", 16 + 8 * i, 12)
        obj = bpy.data.objects.new(f"Pic{i}", None)
        obj.empty_display_type = "IMAGE"
        obj.data = picture
        obj.empty_display_size = 0.6 + 0.2 * i
        obj.empty_image_offset = (-0.5, -0.5)
        place(obj, rng, spread, 0.5, 1.5)
    place(bpy.data.objects.new("Axes", None), rng, spread)
    place(bpy.data.objects.new("Lamp", bpy.data.lights.new("lamp", "POINT")), rng, spread)
    place(bpy.data.objects.new("Cam", bpy.data.cameras.new("cam")), rng, spread)
    flat = bpy.data.objects.new("Flat", mesh)
    place(flat, rng, spread)
    flat.scale = (1.0, 1.0, 0.0)
    gone = bpy.data.objects.new("Zero", mesh)
    place(gone, rng, spread)
    gone.scale = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()


def reference_pool():
    layer = bpy.context.view_layer
    return [o for o in layer.objects if not o.hide_select and o.visible_get(view_layer=layer)]


def reference_nearest(point, radius):
    point = Vector(point)
    best = None
    for obj in reference_pool():
        gap = images.distance(obj, point) if images.is_image(obj) else box_distance(obj, point)
        if gap <= radius and (best is None or gap < best[0]):
            best = (gap, obj.name)
    return None if best is None else best[1]


def reference_nearest_image(point, radius):
    best = None
    for obj in reference_pool():
        if images.is_image(obj):
            gap = images.distance(obj, point)
            if gap <= radius and (best is None or gap < best[0]):
                best = (gap, obj.name)
    return None if best is None else best[1]


def reference_image_hit(origin, direction, limit):
    best = None
    for obj in reference_pool():
        found = images.ray(obj, origin, direction) if images.is_image(obj) else None
        if found is not None and found <= limit and (best is None or found < best[0]):
            best = (found, obj.name)
    return best
