from . import brush_distance, file_actions, placement, start_view, volume_prefs
from .panel import ROW, cell
from .shortcuts import ACTIONS, INPUTS, OUTLINES

LABELS = dict(ACTIONS)


def chooser(rows, choosing):
    title = "Choose an action" if choosing == "*" else "Action for " + dict(INPUTS)[choosing]
    rows.card(title)
    rows.grid([cell("scpick:" + key, label) for key, label in ACTIONS], ROW, 3)
    rows.row([cell("sccancel", "Cancel")])


def capture(rows, settings):
    rows.card("Press A, B, X, Y or a stick")
    rows.row([cell("heading", "For: " + LABELS[settings["capture"]], "label")])
    rows.row([cell("sccancel", "Cancel")])


def shortcuts(rows, settings):
    rows.card("Controller shortcuts")
    for key, label in INPUTS:
        rows.row([cell("in:" + key, label, "label", weight=2.0),
                  cell("scset:" + key, LABELS[settings["shortcuts"].get(key, "none")],
                       on=key == settings.get("assigned"), weight=3.0)])
    rows.row([cell("scset:*", "Assign by pressing a button", weight=3.0),
              cell("screset", "Reset", weight=1.0)])


def display(rows, settings):
    rows.card("Display")
    rows.row([cell("outline-label", "Object outline", "label", weight=1.6)]
             + [cell("outline:" + name, name.title(), "toggle", on=settings["outline"] == name)
                for name in OUTLINES])
    rows.row([cell("showstatus", "Mode and brush label at the left hand", "toggle",
                   on=settings["status"])])
    rows.row([cell("showhints", "Button hints at the right controller", "toggle", on=settings["hints"])])
    rows.row([cell("showaxes", "Show mirror axes (X red, Y green, Z blue)", "toggle",
                   on=settings["axes"])])
    rows.row([cell("showhalo", "Light up the plane of an active symmetry", "toggle",
                   on=settings["halo"])])


def brush_card(rows_, distance):
    rows_.card("Brushes")
    rows_.row([cell("bd-label", "Sphere distance", "label", weight=2.0),
               cell("bd:-1", "-", weight=1.0),
               cell("bd-value", brush_distance.text(distance), "label", weight=2.0),
               cell("bd:1", "+", weight=1.0)])
    rows_.row([cell("bd-hint", "Every brush works with a sphere at this distance from the controller",
                    "label")])


def volume_card(rows_, volume):
    rows_.card("Object volume (experimental)")
    rows_.row([cell("ov", "Clay works on a volume of the object", "toggle", on=volume["on"])])
    rows_.row([cell("vc-label", "Cell size", "label", weight=2.0),
               cell("vc:-1", "-", weight=1.0),
               cell("vc-value", volume_prefs.text(volume["cell"]), "label", weight=2.0),
               cell("vc:1", "+", weight=1.0)])
    rows_.row([cell("vc-hint", "Needs Keep uniform. Smaller cells keep more detail but take longer",
                    "label")])


def start_card(rows_, values):
    rows_.card("Start view")
    for name in start_view.NAMES:
        rows_.row([cell("in:" + name, start_view.LABELS[name], "label", weight=2.0),
                   cell(f"sv:{name}:-1", "-", weight=1.0),
                   cell("val:" + name, start_view.text(values[name]), "label", weight=2.0),
                   cell(f"sv:{name}:1", "+", weight=1.0)])
    rows_.row([cell("svgo", "Go to the world origin", weight=3.0)])


def rows(rows_, state):
    settings = state.get("settings")
    if not settings:
        return
    if settings["capture"]:
        capture(rows_, settings)
    elif settings["choosing"]:
        chooser(rows_, settings["choosing"])
    elif settings["placing"]:
        placed(rows_, settings["placement"])
    else:
        file_actions.card(rows_, state)
        shortcuts(rows_, settings)
        display(rows_, settings)
        brush_card(rows_, settings["distance"])
        volume_card(rows_, settings["volume"])
        start_card(rows_, settings["start"])
        rows_.card("Panel")
        rows_.row([cell("plcopen", "Panel position", "panelhead")])


def placed(rows_, values):
    rows_.card("Panel position")
    rows_.row([cell("plcopen", "Back to settings", "panelhead", on=True)])
    for name in placement.NAMES:
        rows_.row([cell("in:" + name, placement.LABELS[name], "label", weight=2.0),
                   cell(f"plc:{name}:-1", "-", weight=1.0),
                   cell("val:" + name, placement.text(name, values[name]), "label", weight=2.0),
                   cell(f"plc:{name}:1", "+", weight=1.0)])
    rows_.row([cell("plcreset", "Reset position", weight=3.0)])
