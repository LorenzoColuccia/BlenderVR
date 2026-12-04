import bpy

from . import mask_ops, surface

KINDS = {"subdivide": "CATMULL_CLARK", "keep": "SIMPLE"}
PROPS = {"sculpt": "sculpt_levels", "view": "levels"}
NAMES = {"sculpt": "Sculpt", "view": "View"}
NO_OBJECT = "No object in Sculpt Mode"
FAILED = "Blender could not subdivide this mesh"
NO_LEVELS = "No Multires levels yet: use Subdivide"


def faces_at(obj, level):
    mesh = obj.data
    if level <= 0:
        return len(mesh.polygons)
    return len(mesh.loops) * 4 ** (level - 1)


def state():
    obj = mask_ops.sculpt_object()
    if obj is None:
        return None
    item = mask_ops.multires_of(obj)
    if item is None:
        return {"total": 0, "sculpt": 0, "view": 0, "faces": faces_at(obj, 0),
                "next_faces": faces_at(obj, 1)}
    return {"total": item.total_levels, "sculpt": item.sculpt_levels, "view": item.levels,
            "faces": faces_at(obj, item.sculpt_levels),
            "next_faces": faces_at(obj, item.total_levels + 1)}


def subdivide(kind):
    obj = mask_ops.sculpt_object()
    if obj is None or kind not in KINDS:
        return False, NO_OBJECT, 0
    if mask_ops.dyntopo_on(obj):
        return False, mask_ops.WITH_DYNTOPO, 0
    item = mask_ops.multires_of(obj)
    total = 0 if item is None else item.total_levels
    faces = faces_at(obj, total + 1)
    if faces > mask_ops.MAX_FACES:
        return False, f"Too many faces: about {faces / 1e6:.1f}M", 0
    made = item is None
    if made:
        item = obj.modifiers.new("Multires", "MULTIRES")
    if not mask_ops.run(bpy.ops.object.multires_subdivide, modifier=item.name, mode=KINDS[kind]):
        if made:
            obj.modifiers.remove(item)
        return False, FAILED, 0
    item.levels = item.total_levels
    surface.mark_changed()
    return True, None, 1


def step(which, delta):
    obj = mask_ops.sculpt_object()
    if obj is None or which not in PROPS:
        return False, NO_OBJECT, 0
    item = mask_ops.multires_of(obj)
    if item is None or item.total_levels == 0:
        return False, NO_LEVELS, 0
    current = getattr(item, PROPS[which])
    target = max(0, min(item.total_levels, current + int(delta)))
    if target == current:
        edge = "top" if delta > 0 else "lowest"
        return False, f"{NAMES[which]} level is already the {edge}", 0
    setattr(item, PROPS[which], target)
    surface.mark_changed()
    return True, f"{NAMES[which]} level {target}/{item.total_levels}", 1
