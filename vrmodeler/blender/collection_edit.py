import bpy

from . import array_ops, object_ops
from .collection_base import find, is_root, own_objects, path_to, scene_root


def show(name, value):
    collection = find(name)
    if collection is None:
        return False
    if is_root(collection):
        members = own_objects(collection)
        done = bool(members)
        for obj in members:
            try:
                obj.hide_set(not value)
            except RuntimeError:
                done = False
        return done
    chain = path_to(collection)
    if not chain:
        return False
    if value:
        for layer in chain:
            layer.exclude = False
            layer.hide_viewport = False
    else:
        chain[-1].hide_viewport = True
    return True


def render(name, value):
    collection = find(name)
    if collection is None:
        return False
    if is_root(collection):
        for obj in collection.objects:
            if not array_ops.hidden(obj):
                obj.hide_render = not value
        return True
    collection.hide_render = not value
    return True


def parent_of(collection):
    root = scene_root()
    for candidate in [root] + list(root.children_recursive):
        if collection.name in candidate.children:
            return candidate
    return root


def delete(name):
    collection = find(name)
    if collection is None or is_root(collection) or not object_ops.object_mode():
        return None
    parent = parent_of(collection)
    for obj in list(collection.objects):
        if obj.name not in parent.objects:
            parent.objects.link(obj)
        collection.objects.unlink(obj)
    for child in list(collection.children):
        collection.children.unlink(child)
        if child.name not in parent.children:
            parent.children.link(child)
    bpy.data.collections.remove(collection)
    return parent.name
