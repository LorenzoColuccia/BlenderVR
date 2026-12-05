from . import pages, settings_actions
from .toolstate import MODE_TABS


def build(menu, detail=True):
    state = dict(menu.scene.panel_state())
    if detail and state.get("voxel") is not None:
        state["voxel_faces"] = menu.scene.voxel_faces(state["voxel"])
    mode = menu.tools.sync(state.get("mode"))
    tools = menu.tools
    state.update(mode=mode, radius=menu.sculpt.radius, fps=menu.fps(), tool=tools.tool,
                 expanded=tools.expanded, cat=tools.tab, page=tools.current_page(),
                 tabs=MODE_TABS[mode], extend=tools.extend, segments=tools.segments,
                 adding=tools.adding, open_mod=tools.open_mod, note=tools.note,
                 shape=tools.shape, sign=tools.sign, stabilizer=menu.sculpt.stabilize)
    if mode == "SCULPT" and state["page"] == "Brushes":
        state["catalog"] = menu.scene.brush_catalog()
    if state["page"] == "Settings" and menu.shortcuts is not None:
        state["settings"] = settings_actions.state(menu)
    if state["page"] == "Images":
        state["files"] = menu.browser().view()
    if state["page"] == "Look":
        state["look"] = menu.scene.look_state()
        state["lens"] = menu.shortcuts.prefs.lens if menu.shortcuts is not None else "off"
    if state["page"] == "Modifiers" and state.get("can_edit"):
        state["modifiers"] = menu.scene.modifier_state()
    state["status"] = pages.status(state)
    return state
