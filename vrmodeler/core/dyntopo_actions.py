from . import dyntopo_spec
from .panel import cell


def card(rows, state):
    info = state.get("dyntopo")
    if info is None:
        return
    rows.card("Dyntopo (experimental)")
    rows.row([cell("dyn:toggle", "Dynamic topology", "toggle", on=info["on"], weight=2.0)]
             + [cell("dyn:" + key, label, "toggle", on=info["method"] == key, weight=1.0)
                for key, label in dyntopo_spec.METHODS])
    if info["method"] == "BRUSH":
        rows.row([cell("dynpct", dyntopo_spec.percent_label(info["percent"]), "slider",
                       value=dyntopo_spec.percent_unit(info["percent"]))])
    else:
        rows.row([cell("dynedge", dyntopo_spec.edge_label(info["edge"], info["faces"]), "slider",
                       value=dyntopo_spec.edge_unit(info["edge"]))])
    rows.row([cell("dyn-info", state.get("dyntopo_note") or dyntopo_spec.HINT, "label")])


def on_dyntopo(menu, name, item):
    if name == "toggle":
        done, text, steps = menu.scene.dyntopo_toggle()
        menu.tools.dyntopo_note = None if done else text
        menu.log.push("dyntopo", steps)
    elif menu.scene.dyntopo_method(name):
        menu.tools.dyntopo_note = None


def slide(menu, key, unit):
    if key == "dynedge":
        menu.scene.dyntopo_edge(dyntopo_spec.unit_edge(unit))
    elif key == "dynpct":
        menu.scene.dyntopo_percent(dyntopo_spec.unit_percent(unit))
    else:
        return False
    menu.tools.dyntopo_note = None
    return True


HANDLERS = {"dyn": on_dyntopo}
