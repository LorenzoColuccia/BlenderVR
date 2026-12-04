from . import multires_spec
from .panel import cell

KINDS = (("subdivide", "Subdivide"), ("keep", "Keep shape"))
SHORTCUTS = {"mres_up": 1, "mres_down": -1}
SIDES = dict(multires_spec.SIDES)


def stepper(which, label, info):
    level = info[which]
    return [cell(f"mres:{which}-", "-", enabled=level > 0, weight=1.0),
            cell(f"mres-{which}", multires_spec.level_text(label, level, info["total"]), "label",
                 weight=3.0),
            cell(f"mres:{which}+", "+", enabled=level < info["total"], weight=1.0)]


def card(rows, state):
    info = state.get("multires")
    if info is None:
        return
    rows.card("Multires")
    if info["total"]:
        for which, label in multires_spec.SIDES:
            rows.row(stepper(which, label, info))
    rows.row([cell("mres:" + key, label) for key, label in KINDS])
    rows.row([cell("mres-info", state.get("multires_note") or multires_spec.summary(info), "label")])


def finish(tools, log, result):
    done, text, steps = result
    tools.multires_note = None if done else text
    log.push("multires", steps)
    return done, text


def on_multires(menu, name, item):
    scene = menu.scene
    if name in dict(KINDS):
        finish(menu.tools, menu.log, scene.multires_subdivide(name))
    elif name[-1:] in ("+", "-") and name[:-1] in SIDES:
        finish(menu.tools, menu.log, scene.multires_step(name[:-1], 1 if name[-1] == "+" else -1))


def shortcut(session, action):
    _, text = finish(session.tool_state, session.undo_log,
                     session.scene.multires_step("sculpt", SHORTCUTS[action]))
    session.tool_state.note = text


HANDLERS = {"mres": on_multires}
