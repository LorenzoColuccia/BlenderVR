import time

import bpy
import numpy as np

from . import images

TTL = 0.5
MARGIN = 0.005
SQRT3 = 3.0 ** 0.5


def bulk(collection, name, dtype, count, width=1):
    data = np.empty(count * width, dtype=dtype)
    if count:
        collection.foreach_get(name, data)
    return data


def local_boxes(objects, count, pictures):
    corners = bulk(objects, "bound_box", np.float32, count, 24).reshape(count, 8, 3)
    low = corners.min(axis=1).astype(np.float64)
    high = corners.max(axis=1).astype(np.float64)
    for row, (x0, y0, x1, y1) in pictures.items():
        low[row] = (x0, y0, 0.0)
        high[row] = (x1, y1, 0.0)
    return low, high


class SceneIndex:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.state = None

    def invalidate(self):
        self.state = None

    def build(self, layer, uids, locked, hidden):
        objects = bpy.data.objects
        count = len(uids)
        shown = np.zeros(count, dtype=np.bool_)
        pictures = {}
        for row, obj in enumerate(objects):
            shown[row] = obj.visible_get(view_layer=layer)
            if images.is_image(obj):
                pictures[row] = images.extent(obj)
        low, high = local_boxes(objects, count, pictures)
        flat = np.zeros(count, dtype=np.bool_)
        flat[np.fromiter(pictures, dtype=np.intp, count=len(pictures))] = True
        free = shown & ~locked
        return {
            "key": (bpy.context.scene.name, layer.name),
            "time": self.clock(),
            "uids": uids,
            "locked": locked,
            "hidden": hidden,
            "all": free,
            "images": free & flat,
            "shown": np.flatnonzero(shown & flat),
            "centre": (low + high) * 0.5,
            "half": (high - low) * 0.5,
            "reach": np.maximum(np.abs(low), np.abs(high)).max(axis=1) * SQRT3,
            "matrices": np.empty(count * 16, dtype=np.float32),
        }

    def current(self):
        layer = bpy.context.view_layer
        objects = bpy.data.objects
        count = len(objects)
        uids = bulk(objects, "session_uid", np.uint32, count)
        locked = bulk(objects, "hide_select", np.bool_, count)
        hidden = bulk(objects, "hide_viewport", np.bool_, count)
        state = self.state
        if (state is None or state["key"] != (bpy.context.scene.name, layer.name)
                or self.clock() - state["time"] >= TTL
                or not np.array_equal(uids, state["uids"])
                or not np.array_equal(locked, state["locked"])
                or not np.array_equal(hidden, state["hidden"])):
            state = self.build(layer, uids, locked, hidden)
            self.state = state
        return state

    def pictures(self):
        state = self.current()
        return [bpy.data.objects[int(row)] for row in state["shown"]]

    def shortlist(self, point, radius, only_images=False):
        state = self.current()
        free = state["images" if only_images else "all"]
        if not free.any():
            return []
        count = len(state["uids"])
        objects = bpy.data.objects
        objects.foreach_get("matrix_world", state["matrices"])
        matrices = state["matrices"].reshape(count, 4, 4)
        origin = np.asarray(point, dtype=np.float64)
        offset = matrices[:, 3, :3] - origin
        spread = np.einsum("kij,kij->k", matrices[:, :3, :3], matrices[:, :3, :3])
        far = np.sqrt(np.einsum("ki,ki->k", offset, offset)) - np.sqrt(spread) * state["reach"]
        rows = np.flatnonzero(free & (far <= radius + MARGIN))
        if len(rows) == 0:
            return []
        part = matrices[rows].astype(np.float64)
        axes = part[:, :3, :3]
        centre = np.einsum("kc,kcr->kr", state["centre"][rows], axes) + part[:, 3, :3]
        half = np.einsum("kc,kcr->kr", state["half"][rows], np.abs(axes))
        outside = np.maximum(np.abs(centre - origin) - half, 0.0)
        rows = rows[(outside * outside).sum(axis=1) <= (radius + MARGIN) ** 2]
        return [objects[int(row)] for row in rows]


INDEX = SceneIndex()
