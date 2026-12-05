import bpy

from ..core import look
from . import theme

SHADING = {"world": "use_world_space_lighting", "cavity": "show_cavity",
           "outline": "show_object_outline"}
RAW = ("type", "light", "color_type", "use_world_space_lighting", "show_cavity",
       "show_object_outline", "show_xray", "show_xray_wireframe")
STATE = {"first": None, "chosen": set(), "refreshed": False}


def settings():
    return bpy.context.window_manager.xr_session_settings


def put(owner, name, value):
    try:
        setattr(owner, name, value)
    except (TypeError, ValueError, RuntimeError, AttributeError):
        return False
    return True


def kind_of(shading):
    if shading.type == "SOLID" and shading.light in ("STUDIO", "MATCAP"):
        return shading.light
    return "WORLD" if shading.type == "MATERIAL" else None


def names(kind):
    lights = bpy.context.preferences.studio_lights
    if not len(lights) and not STATE["refreshed"]:
        STATE["refreshed"] = True
        lights.refresh()
    return look.ordered([light.name for light in lights if light.type == kind])


def current(shading):
    try:
        return shading.studio_light
    except (TypeError, RuntimeError):
        return None


def xray_attr(shading):
    return "show_xray_wireframe" if shading.type == "WIREFRAME" else "show_xray"


def raw():
    xr = settings()
    shading = xr.shading
    data = {attr: getattr(shading, attr) for attr in RAW}
    data["floor"] = xr.show_floor
    data["name"] = current(shading) if kind_of(shading) else None
    return data


def remember():
    if STATE["first"] is None:
        STATE["first"] = raw()
        kind = kind_of(settings().shading)
        if kind:
            STATE["chosen"].add(kind)


def seed(shading):
    if "MATCAP" not in STATE["chosen"]:
        STATE["chosen"].add("MATCAP")
        listing = names("MATCAP")
        if listing:
            put(shading, "studio_light", listing[0])


def restore(data):
    xr = settings()
    shading = xr.shading
    for attr in ("type", "light"):
        put(shading, attr, data[attr])
    kind = kind_of(shading)
    if kind and data["name"] in names(kind):
        put(shading, "studio_light", data["name"])
    for attr in RAW[2:]:
        put(shading, attr, data[attr])
    put(xr, "show_floor", data["floor"])


def read():
    xr = settings()
    shading = xr.shading
    kind = kind_of(shading)
    listing = names(kind) if kind else []
    name = current(shading) if kind else None
    return {"type": shading.type, "light": shading.light, "color": shading.color_type,
            "world": shading.use_world_space_lighting, "cavity": shading.show_cavity,
            "outline": shading.show_object_outline, "xray": getattr(shading, xray_attr(shading)),
            "floor": xr.show_floor, "name": name,
            "index": listing.index(name) if name in listing else -1, "count": len(listing)}


class LookScene:
    def look_state(self):
        try:
            remember()
            return read()
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def look_set(self, key, value):
        remember()
        xr = settings()
        shading = xr.shading
        if key == "type" and value in look.TYPE_KEYS:
            return put(shading, "type", value)
        if key == "color" and value in look.COLOR_KEYS:
            return put(shading, "color_type", value)
        if key == "light" and value in look.LIGHT_KEYS:
            changed = shading.light != value
            done = put(shading, "light", value)
            if done and changed and value == "MATCAP" and shading.type == "SOLID":
                seed(shading)
            return done
        if key in SHADING:
            return put(shading, SHADING[key], bool(value))
        if key == "xray":
            return put(shading, xray_attr(shading), bool(value))
        if key == "floor":
            return put(xr, "show_floor", bool(value))
        return False

    def look_step(self, step):
        remember()
        shading = settings().shading
        kind = kind_of(shading)
        listing = names(kind) if kind else []
        if len(listing) < 2:
            return False
        name = current(shading)
        index = listing.index(name) if name in listing else (-1 if step > 0 else 0)
        STATE["chosen"].add(kind)
        return put(shading, "studio_light", listing[(index + step) % len(listing)])

    def look_reset(self):
        remember()
        restore(STATE["first"])

    def look_forget(self):
        STATE.update(first=None, chosen=set(), refreshed=False)

    def axis_colors(self):
        return theme.axis_colors()
