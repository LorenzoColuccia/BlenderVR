from . import placement
from .panel import ROW, cell
from .shortcuts import ACTIONS, INPUTS, OUTLINES

LABELS = dict(ACTIONS)


def chooser(rows, choosing):
    title = "Choose an action" if choosing == "*" else "Action for " + dict(INPUTS)[choosing]
    rows.row([cell("heading", title, "heading")], ROW * 0.8)
    rows.grid([cell("scpick:" + key, label) for key, label in ACTIONS], ROW, 3)
    rows.row([cell("sccancel", "Cancel")])


def rows(rows_, state):
    settings = state.get("settings")
    if not settings:
        return
    if settings["capture"]:
        rows_.row([cell("heading", "Press A, B, X, Y or a stick for: "
                        + LABELS[settings["capture"]], "heading")], ROW)
        rows_.row([cell("sccancel", "Cancel")])
        return
    if settings["choosing"]:
        chooser(rows_, settings["choosing"])
        return
    if settings["placing"]:
        placed(rows_, settings["placement"])
        return
    rows_.row([cell("heading", "Controller shortcuts", "heading")], ROW * 0.8)
    for key, label in INPUTS:
        rows_.row([cell("in:" + key, label, "label", weight=2.0),
                   cell("scset:" + key, LABELS[settings["shortcuts"].get(key, "none")],
                        on=key == settings.get("assigned"), weight=3.0)])
    rows_.row([cell("scset:*", "Assign by pressing a button", weight=3.0),
               cell("screset", "Reset", weight=1.0)])
    rows_.row([cell("heading2", "Display", "heading")], ROW * 0.8)
    rows_.row([cell("outline-label", "Object outline", "label", weight=1.6)]
              + [cell("outline:" + name, name.title(), "toggle", on=settings["outline"] == name)
                 for name in OUTLINES])
    rows_.row([cell("showstatus", "Mode and brush label at the left hand", "toggle",
                    on=settings["status"])])
    rows_.row([cell("plcopen", "Panel position", "panelhead")])


def placed(rows_, values):
    rows_.row([cell("plcopen", "Panel position", "panelhead", on=True)])
    for name in placement.NAMES:
        rows_.row([cell("in:" + name, placement.LABELS[name], "label", weight=2.0),
                   cell(f"plc:{name}:-1", "-", weight=1.0),
                   cell("val:" + name, placement.text(name, values[name]), "label", weight=2.0),
                   cell(f"plc:{name}:1", "+", weight=1.0)])
    rows_.row([cell("plcreset", "Reset position", weight=3.0)])
