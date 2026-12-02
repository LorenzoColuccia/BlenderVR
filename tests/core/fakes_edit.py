FACE = {"kind": "FACE", "index": 0, "point": (0.0, 2.0, 1.0),
        "points": [(-0.1, 2.0, 0.9), (0.1, 2.0, 0.9), (0.1, 2.0, 1.1), (-0.1, 2.0, 1.1)]}


class FakeEditMixin:
    def setup_edit(self):
        self.edit_object = None
        self.select_mode = [True, False, False]
        self.element = None
        self.edit_calls = []
        self.added = []
        self.mods = []
        self.images = []
        self.preferences = {}
        self.voxel = 0.01
        self.folder = None
        self.capacity = 256

    def current_mode(self):
        if self.sculpt_object is not None:
            return "SCULPT"
        return "EDIT" if self.edit_object is not None else "OBJECT"

    def edit_target(self):
        return self.edit_object

    def active_name(self):
        return self.sculpt_object or self.edit_object or (self.selection or [None])[0]

    def edit_state(self):
        return {"select_mode": tuple(self.select_mode), "counts": (1, 8)}

    def edit_pick(self, origin, direction):
        return self.element

    def edit_select(self, element, extend):
        self.edit_calls.append(("select", element["index"], extend))
        return True

    def edit_select_all(self, action):
        self.edit_calls.append(("select_all", action))
        return True

    def edit_op(self, name):
        self.edit_calls.append(("op", name))
        return True

    def edit_begin(self, tool, element, options):
        self.edit_calls.append(("begin", tool, element["index"], options["segments"]))
        return True

    def edit_update(self, value):
        self.edit_calls.append(("update", value))

    def edit_end(self, commit, label):
        self.edit_calls.append(("end", commit, label))
        return commit

    def set_select_mode(self, index):
        self.select_mode = [i == index for i in range(3)]

    def add_primitive(self, kind, location, size):
        self.added.append((kind, tuple(location), size))
        return True

    def object_op(self, name):
        self.edit_calls.append(("object", name))
        return True

    def modifier_state(self):
        return [dict(m, values=dict(m["values"])) for m in self.mods]

    def find_mod(self, name):
        return next(m for m in self.mods if m["name"] == name)

    def modifier_add(self, kind):
        name = kind.title()
        values = {"MIRROR": {"use_axis:0": True, "use_axis:1": False, "use_axis:2": False},
                  "SUBSURF": {"levels": 1}, "BEVEL": {"width": 0.01, "segments": 1}}
        self.mods.append({"name": name, "type": kind, "show": True,
                          "values": values.get(kind, {})})
        return name

    def modifier_remove(self, name):
        self.mods.remove(self.find_mod(name))
        return True

    def modifier_move(self, name, delta):
        index = self.mods.index(self.find_mod(name))
        target = index + delta
        if not 0 <= target < len(self.mods):
            return False
        self.mods.insert(target, self.mods.pop(index))
        return True

    def modifier_apply(self, name):
        self.edit_calls.append(("apply", name))
        return self.modifier_remove(name)

    def modifier_get(self, name, prop):
        mod = self.find_mod(name)
        return mod["show"] if prop == "show_viewport" else mod["values"].get(prop)

    def modifier_set(self, name, prop, value):
        mod = self.find_mod(name)
        if prop == "show_viewport":
            mod["show"] = bool(value)
        else:
            mod["values"][prop] = value

    def image_folder(self):
        return self.folder

    def remember_folder(self, folder):
        self.folder = folder

    def add_image(self, path, location, rotation, size):
        name = path.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
        self.add(name, location, radius=size / 2.0, rot=rotation)
        self.images.append((name, path, size))
        return name

    def nearest_image(self, point, radius):
        names = {name for name, _, _ in self.images}
        best = None
        for name in names:
            gap = self.gap(name, point)
            if gap <= radius and (best is None or gap < best[0]):
                best = (gap, name)
        return None if best is None else best[1]

    def load_preferences(self):
        return dict(self.preferences)

    def save_preferences(self, data):
        self.preferences = data

    def undo_capacity(self):
        return self.capacity

    def mask_op(self, name):
        self.edit_calls.append(("mask", name))
        return True

    def voxel_remesh(self):
        self.edit_calls.append(("remesh",))
        return (self.voxel >= 0.002, None if self.voxel >= 0.002 else "Voxel too small")

    def set_voxel(self, world):
        self.voxel = world
