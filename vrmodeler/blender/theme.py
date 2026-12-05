import bpy

WIDGET_FALLBACK = {"outline": (0.239, 0.239, 0.239, 1.0), "inner": (0.329, 0.329, 0.329, 1.0),
                   "inner_sel": (0.278, 0.447, 0.702, 1.0), "item": (0.278, 0.447, 0.702, 1.0),
                   "text": (0.902, 0.902, 0.902, 1.0), "text_sel": (1.0, 1.0, 1.0, 1.0),
                   "roundness": 0.4}
WIDGET_OVERRIDES = {"wcol_toolbar_item": {"inner": (0.157, 0.157, 0.157, 1.0)},
                    "wcol_tab": {"inner": (0.114, 0.114, 0.114, 1.0),
                                 "inner_sel": (0.188, 0.188, 0.188, 1.0)},
                    "wcol_numslider": {"inner": (0.157, 0.157, 0.157, 1.0)}}
WIDGETS = ("wcol_regular", "wcol_toggle", "wcol_numslider", "wcol_tool", "wcol_toolbar_item",
           "wcol_tab", "wcol_radio")
REGIONS = {"panel": (0.188, 0.188, 0.188, 0.97), "header": (0.188, 0.188, 0.188, 1.0),
           "toolheader": (0.188, 0.188, 0.188, 1.0), "toolbar": (0.114, 0.114, 0.114, 1.0),
           "body": (0.157, 0.157, 0.157, 1.0), "footer": (0.114, 0.114, 0.114, 1.0),
           "tabs": (0.114, 0.114, 0.114, 1.0), "dock": (0.114, 0.114, 0.114, 1.0),
           "panelhead": (0.239, 0.239, 0.239, 1.0), "tooltip": (0.094, 0.094, 0.094, 0.98)}
EDIT = {"vertex": (0.0, 0.0, 0.0, 1.0), "vertex_select": (1.0, 0.478, 0.0, 1.0),
        "edge_select": (1.0, 0.6, 0.0, 1.0), "wire_edit": (0.0, 0.0, 0.0, 0.85),
        "face_select": (1.0, 0.639, 0.0, 0.2)}
CACHE = {}


def rgba(value, alpha=1.0):
    value = tuple(float(v) for v in value)
    return value if len(value) == 4 else value + (alpha,)


def read(owner, path, fallback, alpha=1.0):
    try:
        for name in path.split("."):
            owner = getattr(owner, name)
        return rgba(owner, alpha)
    except (AttributeError, TypeError, ValueError):
        return fallback


def current_theme():
    try:
        return bpy.context.preferences.themes[0]
    except (AttributeError, IndexError):
        return None


def load():
    found = current_theme()
    widgets = {}
    for name in WIDGETS:
        base = dict(WIDGET_FALLBACK, **WIDGET_OVERRIDES.get(name, {}))
        owner = getattr(getattr(found, "user_interface", None), name, None)
        for key in ("outline", "inner", "inner_sel", "item", "text", "text_sel"):
            base[key] = read(owner, key, base[key])
        base["roundness"] = float(getattr(owner, "roundness", base["roundness"]))
        widgets[name] = base
    regions = dict(REGIONS)
    space = getattr(getattr(found, "view_3d", None), "space", None)
    header = read(space, "header", regions["header"])
    regions["header"] = header[:3] + (1.0,)
    regions["toolheader"] = regions["header"]
    regions["panelhead"] = read(getattr(found, "user_interface", None), "panel_header",
                                regions["panelhead"])[:3] + (1.0,)
    edit = {key: read(getattr(found, "view_3d", None), key, value) for key, value in EDIT.items()}
    edit["face_select"] = edit["face_select"][:3] + (max(edit["face_select"][3], 0.2),)
    return {"widgets": widgets, "regions": regions, "edit": edit}


def colors():
    if "all" not in CACHE:
        CACHE["all"] = load()
    return CACHE["all"]


def edit_colors():
    return colors()["edit"]


def reset():
    CACHE.clear()
