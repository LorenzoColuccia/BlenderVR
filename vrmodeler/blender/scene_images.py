import bpy
from mathutils import Vector

from . import images


class ImageScene:
    def image_folder(self):
        return images.start_folder()

    def remember_folder(self, folder):
        images.LAST["folder"] = folder

    def add_image(self, path, location, rotation, size):
        return images.add_image(path, location, rotation, size)

    def nearest_image(self, point, radius):
        best = None
        for obj in images.visible():
            if obj.hide_select:
                continue
            gap = images.distance(obj, point)
            if gap <= radius and (best is None or gap < best[0]):
                best = (gap, obj.name)
        return None if best is None else best[1]

    def image_hit(self, origin, direction, limit):
        best = None
        for obj in images.visible():
            if obj.hide_select:
                continue
            found = images.ray(obj, origin, direction)
            if found is not None and found <= limit and (best is None or found < best[0]):
                best = (found, obj.name)
        return best

    def pick_with_images(self, origin, direction, limit, mesh_hit):
        found = self.image_hit(origin, direction, limit)
        if mesh_hit is None:
            return None if found is None else found[1]
        location, name = mesh_hit
        if found is not None and found[0] < (Vector(location) - Vector(origin)).length:
            return found[1]
        return name

    def image_gap(self, obj, point):
        return images.distance(obj, point) if images.is_image(obj) else None

    def image_box(self, obj):
        return images.box(obj) if images.is_image(obj) else None

    def image_objects(self):
        return [o.name for o in images.visible(bpy.context.view_layer)]
