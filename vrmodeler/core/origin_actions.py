from . import origin_math
from .collection_actions import object_step
from .commands import parents_first


def on_geometry(menu, name, item):
    scene = menu.scene
    items = [(n, origin_math.bounds_center(scene.box(n))) for n in scene.selected()]
    object_step(menu, bool(items) and scene.set_origins(items), "Origin to Geometry")


def on_world(menu, name, item):
    scene = menu.scene
    names = scene.selected()
    moved = origin_math.to_world([(n, scene.get_pose(n)) for n in names])
    for n, loc, rot in parents_first(scene, moved):
        scene.set_pose(n, (loc, rot))
    object_step(menu, bool(moved), "Object to World Origin")


ACTIONS = {"geometry": on_geometry, "world": on_world}
HANDLERS = {"org": lambda menu, name, item: ACTIONS[name](menu, name, item)}
