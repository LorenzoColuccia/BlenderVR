TYPES = (("WIREFRAME", "Wire"), ("SOLID", "Solid"), ("MATERIAL", "Material"))
LIGHTS = (("STUDIO", "Studio"), ("MATCAP", "MatCap"), ("FLAT", "Flat"))
COLORS = (("MATERIAL", "Material"), ("OBJECT", "Object"), ("SINGLE", "Single"),
          ("VERTEX", "Vertex"))
EFFECTS = (("cavity", "Cavity"), ("outline", "Outline"), ("xray", "X-ray"), ("floor", "Floor"))
TYPE_KEYS = tuple(key for key, _ in TYPES)
LIGHT_KEYS = tuple(key for key, _ in LIGHTS)
COLOR_KEYS = tuple(key for key, _ in COLORS)
EFFECT_KEYS = tuple(key for key, _ in EFFECTS)
FIRST = ("clay_",)
LAST = ("check_", "brush_thumbnail")
SUFFIXES = (".exr", ".sl", ".hdr", ".png", ".jpg")


def rank(name):
    if name.startswith(FIRST):
        return 0
    return 2 if name.startswith(LAST) else 1


def ordered(names):
    return sorted(names, key=lambda name: (rank(name), name))


def title(name):
    if not name:
        return "-"
    for suffix in SUFFIXES:
        if name.endswith(suffix):
            name = name[:-len(suffix)]
            break
    return name.replace("_", " ").title()


def name_text(state):
    name = state.get("name")
    if not name:
        return "-"
    count, index = state.get("count") or 0, state.get("index", -1)
    if count > 1 and index >= 0:
        return f"{title(name)}  {index + 1}/{count}"
    return title(name)


def enabled(state):
    kind = state.get("type")
    solid = kind == "SOLID"
    return {"light": solid, "color": solid, "name": (state.get("count") or 0) > 1,
            "world": solid and state.get("light") == "STUDIO", "cavity": solid,
            "outline": solid, "xray": kind in ("SOLID", "WIREFRAME"), "floor": True}
