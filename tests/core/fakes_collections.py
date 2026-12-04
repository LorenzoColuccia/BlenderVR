class FakeCollectionMixin:
    def setup_collections(self):
        self.groups = {"Collection": []}
        self.colors = {}
        self.types = {}
        self.hidden = set()
        self.unrendered = set()
        self.off = set()
        self.norender = set()
        self.root_group = "Scene Collection"
        self.active_group = ""
        self.group_calls = []

    def collection_list(self):
        return [{"name": name, "color": self.colors.get(name, "NONE"), "count": len(members),
                 "show": name not in self.off, "render": name not in self.norender,
                 "root": name == self.root_group, "active": name == self.active_group}
                for name, members in self.groups.items()
                if members or name != self.root_group]

    def collection_view(self, name, start, limit):
        if name not in self.groups:
            return None
        members = sorted(self.groups[name], key=str.lower)
        total = len(members)
        start = min(max(0, start), (total - 1) // limit * limit if total else 0)
        rows = [{"name": n, "type": self.types.get(n, "MESH"), "selected": n in self.selection,
                 "show": n not in self.hidden, "render": n not in self.unrendered}
                for n in members[start:start + limit]]
        return {"name": name, "total": total, "start": start, "rows": rows,
                "show": name not in self.off, "render": name not in self.norender,
                "root": name == self.root_group, "active": name == self.active_group}

    def collection_new(self):
        name = "Collection" if "Collection" not in self.groups else f"Collection.{len(self.groups):03d}"
        self.groups[name] = []
        self.group_calls.append(("new", name))
        return name

    def collection_select(self, name):
        self.group_calls.append(("select", name))
        if self.current_mode() != "OBJECT" or name in self.hidden:
            return False
        self.selection = [name]
        return True

    def object_visibility(self, name, kind, value):
        self.group_calls.append(("visibility", name, kind, value))
        table = self.hidden if kind == "viewport" else self.unrendered
        (table.discard if value else table.add)(name)
        return True

    def collection_show(self, name, value):
        self.group_calls.append(("show", name, value))
        (self.off.discard if value else self.off.add)(name)
        return True

    def collection_render(self, name, value):
        self.group_calls.append(("render", name, value))
        (self.norender.discard if value else self.norender.add)(name)
        return True

    def collection_delete(self, name):
        self.group_calls.append(("delete", name))
        if self.current_mode() != "OBJECT" or name == self.root_group or name not in self.groups:
            return None
        members = self.groups.pop(name)
        parent = self.root_group
        self.groups.setdefault(parent, [])
        self.groups[parent] += members
        return parent

    def collection_move(self, name):
        self.group_calls.append(("move", name))
        if not self.selection:
            return False
        for members in self.groups.values():
            members[:] = [m for m in members if m not in self.selection]
        self.groups[name] += self.selection
        return True

    def collection_activate(self, name):
        self.group_calls.append(("activate", name))
        self.active_group = name
        return True
