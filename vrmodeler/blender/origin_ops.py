import bpy
from mathutils import Matrix, Vector


def movable(obj):
    return (obj is not None and obj.type == "MESH" and obj.mode == "OBJECT"
            and obj.data.users == 1 and obj.data.shape_keys is None)


def move_origin(obj, point):
    world = obj.matrix_world.copy()
    local = world.inverted_safe() @ Vector(point)
    kids = [(child, child.matrix_world.copy()) for child in obj.children]
    obj.data.transform(Matrix.Translation(-local))
    obj.matrix_world = world @ Matrix.Translation(local)
    for child, matrix in kids:
        child.matrix_world = matrix
    obj.data.update()


def set_origins(items):
    done = False
    for name, point in items:
        obj = bpy.data.objects.get(name)
        if movable(obj):
            move_origin(obj, point)
            done = True
    return done


def depth(name):
    obj = bpy.data.objects.get(name)
    count = 0
    while obj is not None and obj.parent is not None:
        obj, count = obj.parent, count + 1
    return count
