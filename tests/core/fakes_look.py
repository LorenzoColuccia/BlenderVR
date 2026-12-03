NAMES = {"STUDIO": ["studio.sl", "paint.sl", "rim.sl"],
         "MATCAP": ["clay_brown.exr", "clay_green.exr", "basic_bright.exr", "check_gradient.exr"],
         "WORLD": ["city.exr", "forest.exr"]}


class FakeLookMixin:
    def setup_look(self):
        self.look = {"type": "SOLID", "light": "STUDIO", "color": "MATERIAL", "world": False,
                     "cavity": False, "outline": False, "xray": False, "floor": True,
                     "name": "studio.sl", "index": 0, "count": 3}
        self.look_calls = []

    def look_kind(self):
        if self.look["type"] == "SOLID" and self.look["light"] in ("STUDIO", "MATCAP"):
            return self.look["light"]
        return "WORLD" if self.look["type"] == "MATERIAL" else None

    def look_refresh(self, index=0):
        kind = self.look_kind()
        names = NAMES.get(kind, [])
        self.look.update(name=names[index] if names else None, index=index if names else -1,
                         count=len(names))

    def look_state(self):
        return dict(self.look)

    def look_set(self, key, value):
        self.look_calls.append((key, value))
        self.look[key] = value
        if key in ("type", "light"):
            self.look_refresh()
        return True

    def look_step(self, step):
        self.look_calls.append(("step", step))
        count = self.look["count"]
        if count > 1:
            self.look_refresh((self.look["index"] + step) % count)
        return count > 1

    def look_reset(self):
        self.look_calls.append(("reset",))
        self.look.update(type="SOLID", light="STUDIO", color="MATERIAL", world=False, cavity=False,
                         outline=False, xray=False, floor=True)
        self.look_refresh()
