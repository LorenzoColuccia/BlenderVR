from . import collection_bridge, surface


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
        done = collection_bridge.show(name, value)
        surface.mark_changed()
        return done

    def collection_move(self, name):
        return collection_bridge.move(name)

    def collection_activate(self, name):
        return collection_bridge.activate(name)
