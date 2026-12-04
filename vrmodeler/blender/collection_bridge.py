import bpy

from . import array_ops, object_ops
from .collection_base import (
    find,
    hidden_chain,
    is_root,
    layer_of,
    rendered,
    scene_root,
    shown,
)

COLOR_PREFIX = "COLOR_"


def object_kind(obj):
    if obj.type == "EMPTY" and obj.empty_display_type == "IMAGE":
        return "IMAGE"
    return obj.type


def listing():
    scene = bpy.context.scene
    active = bpy.context.view_layer.active_layer_collection.collection
    chain = hidden_chain()
    out = []
    for collection in [scene.collection] + list(scene.collection.children_recursive):
        if collection == scene.collection and not collection.objects:
            continue
        color = getattr(collection, "color_tag", "NONE")
        out.append({"name": collection.name, "color": color, "count": sum(1 for o in collection.objects if not array_ops.hidden(o)),
                    "show": shown(collection, chain), "render": rendered(collection),
                    "root": is_root(collection), "active": collection == active})
    return out


def row(obj, layer, selected, active):
    in_layer = obj.name in layer.objects
    return {"name": obj.name, "type": object_kind(obj), "selected": obj.name in selected,
            "active": obj == active, "show": in_layer and not obj.hide_get(),
            "render": not obj.hide_render, "pick": in_layer and not obj.hide_select,
            "hideable": in_layer}


def view(name, start, limit):
    collection = find(name)
    if collection is None:
        return None
    layer = bpy.context.view_layer
    members = sorted((o for o in collection.objects if not array_ops.hidden(o)),
                     key=lambda o: o.name.lower())
    total = len(members)
    last = (total - 1) // limit * limit if total else 0
    start = min(max(0, start), last)
    selected = {o.name for o in layer.objects.selected}
    rows = [row(o, layer, selected, layer.objects.active) for o in members[start:start + limit]]
    return {"name": collection.name, "total": total, "start": start, "rows": rows,
            "show": shown(collection, hidden_chain()), "render": rendered(collection),
            "root": is_root(collection),
            "active": bpy.context.view_layer.active_layer_collection.collection == collection}


def create():
    collection = bpy.data.collections.new("Collection")
    scene_root().children.link(collection)
    return collection.name


def select(name):
    obj = bpy.data.objects.get(name)
    layer = bpy.context.view_layer
    if obj is None or not object_ops.object_mode() or name not in layer.objects:
        return False
    if obj.hide_get() or obj.hide_select:
        return False
    for other in list(layer.objects.selected):
        other.select_set(False)
    obj.select_set(True)
    layer.objects.active = obj
    return True


def visibility(name, kind, value):
    obj = bpy.data.objects.get(name)
    if obj is None:
        return False
    if kind == "render":
        obj.hide_render = not value
        return True
    if name not in bpy.context.view_layer.objects:
        return False
    try:
        obj.hide_set(not value)
    except RuntimeError:
        return False
    return True


def move(name):
    target = find(name)
    chosen = list(bpy.context.view_layer.objects.selected)
    if target is None or not chosen or not object_ops.object_mode():
        return False
    for obj in chosen:
        for owner in list(obj.users_collection):
            if owner != target:
                owner.objects.unlink(obj)
        if obj.name not in target.objects:
            target.objects.link(obj)
    return True


def activate(name):
    collection = find(name) if name else scene_root()
    layer = layer_of(collection) if collection is not None else None
    if layer is None or layer.exclude:
        return False
    bpy.context.view_layer.active_layer_collection = layer
    return True
