from .collectionpage import PAGE_ROWS


def object_step(menu, done, label):
    if done and menu.scene.undo_push(label):
        menu.log.push("object", 1)


def on_collection(menu, name, item):
    menu.tools.open_collection(name)


def on_new(menu, name, item):
    created = menu.scene.collection_new()
    if created:
        menu.tools.open_collection(created)
    object_step(menu, bool(created), "New Collection")


def on_more(menu, name, item):
    menu.tools.window += max(1, menu.shown)


def on_select(menu, name, item):
    menu.scene.collection_select(name)


def on_visibility(kind):
    def handler(menu, name, item):
        done = menu.scene.object_visibility(name, kind, not item.on)
        object_step(menu, done, "Hide Object" if item.on else "Show Object")
    return handler


def on_show(menu, name, item):
    done = menu.scene.collection_show(menu.tools.collection, not item.on)
    object_step(menu, done, "Hide Collection" if item.on else "Show Collection")


def on_render(menu, name, item):
    done = menu.scene.collection_render(menu.tools.collection, not item.on)
    object_step(menu, done, "Disable Render" if item.on else "Enable Render")


def on_delete(menu, name, item):
    gone = menu.tools.collection
    parent = menu.scene.collection_delete(gone)
    object_step(menu, parent is not None, "Delete Collection")
    if parent is None:
        return
    if parent in [entry["name"] for entry in menu.scene.collection_list()]:
        menu.tools.open_collection(parent)
    else:
        menu.tools.utility = None
        menu.tools.collection = None


def on_page(menu, name, item):
    menu.tools.rows_from = max(0, menu.tools.rows_from + int(name) * PAGE_ROWS)


def on_move(menu, name, item):
    object_step(menu, menu.scene.collection_move(menu.tools.collection), "Move to Collection")


def on_active(menu, name, item):
    target = "" if item.on else menu.tools.collection
    menu.scene.collection_activate(target)


HANDLERS = {"coll": on_collection, "collnew": on_new, "collmore": on_more, "osel": on_select,
            "oshow": on_visibility("viewport"), "orender": on_visibility("render"),
            "cshow": on_show, "crender": on_render, "cdelete": on_delete, "opage": on_page,
            "cmove": on_move, "cactive": on_active}
