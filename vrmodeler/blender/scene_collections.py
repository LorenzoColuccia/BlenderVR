from . import collection_bridge, collection_edit, surface


class CollectionScene:
    def collection_list(self):
        return collection_bridge.listing()

    def collection_view(self, name, start, limit):
        return collection_bridge.view(name, start, limit)

    def collection_new(self):
        return collection_bridge.create()

    def collection_select(self, name):
        return collection_bridge.select(name)

    def object_visibility(self, name, kind, value):
        done = collection_bridge.visibility(name, kind, value)
        surface.mark_changed()
        return done

    def collection_show(self, name, value):
        done = collection_edit.show(name, value)
        surface.mark_changed()
        return done

    def collection_render(self, name, value):
        return collection_edit.render(name, value)

    def collection_delete(self, name):
        parent = collection_edit.delete(name)
        if parent is not None:
            surface.mark_changed()
        return parent

    def collection_move(self, name):
        return collection_bridge.move(name)

    def collection_activate(self, name):
        return collection_bridge.activate(name)
