import bpy

from . import array_ops


def scene_root():
    return bpy.context.scene.collection


def find(name):
    root = scene_root()
    if name == root.name:
        return root
    return next((c for c in root.children_recursive if c.name == name), None)


def layers():
    found = {}

    def walk(layer):
        found[layer.collection.name_full] = layer
        for child in layer.children:
            walk(child)

    walk(bpy.context.view_layer.layer_collection)
    return found


def layer_of(collection):
    return layers().get(collection.name_full)


def is_root(collection):
    return collection == scene_root()


def hidden_chain():
    found = {}

    def walk(layer, above):
        now = above or layer.exclude or layer.hide_viewport
        found[layer.collection.name_full] = now
        for child in layer.children:
            walk(child, now)

    walk(bpy.context.view_layer.layer_collection, False)
    return found


def own_objects(collection):
    inside = bpy.context.view_layer.objects
    return [o for o in collection.objects if o.name in inside and not array_ops.hidden(o)]


def shown(collection, chain):
    if is_root(collection):
        members = own_objects(collection)
        return any(not o.hide_get() for o in members) if members else True
    return not chain.get(collection.name_full, True)


def rendered(collection):
    if is_root(collection):
        members = [o for o in collection.objects if not array_ops.hidden(o)]
        return any(not o.hide_render for o in members) if members else True
    return not collection.hide_render


def path_to(collection):
    found = []

    def walk(layer):
        for child in layer.children:
            found.append(child)
            if child.collection == collection or walk(child):
                return True
            found.pop()
        return False

    walk(bpy.context.view_layer.layer_collection)
    return found
