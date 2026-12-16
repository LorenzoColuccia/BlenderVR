from . import pages, settings_actions
from .collectionpage import PAGE_ROWS
from .toolstate import COLLECTION, MODE_TABS


def outliner(menu, tools):
    info = menu.scene.collection_view(tools.collection, tools.rows_from, PAGE_ROWS)
    if info is not None:
        tools.rows_from = info["start"]
    return info


def build(menu, detail=True):
    state = dict(menu.scene.panel_state())
    if detail and state.get("voxel") is not None:
        state["voxel_faces"] = menu.scene.voxel_faces(state["voxel"])
    mode = menu.tools.sync(state.get("mode"))
    tools = menu.tools
    state.update(mode=mode, radius=menu.sculpt.radius, fps=menu.fps(), tool=tools.tool,
                 page=tools.current_page(),
                 tabs=MODE_TABS[mode], extend=tools.extend, segments=tools.segments,
                 adding=tools.adding, open_mod=tools.open_mod, note=tools.note, bool_note=tools.bool_note,
                 array_note=tools.array_note,
                 shape=tools.shape, sign=tools.sign, uniform=tools.uniform, clay_single=tools.clay_single,
                 clay_new=tools.clay_new, stabilizer=menu.sculpt.stabilize,
                 brush_distance=tools.brush_distance, deform_strength=tools.deform_strength,
                 deform_rotate=tools.deform_rotate, deform_continuous=tools.deform_continuous,
                 deform_normal=tools.deform_normal, deform_falloff=tools.deform_falloff,
                 rulers=len(tools.rulers), ruler_list=tools.rulers, color_hsv=tools.color_hsv,
                 color_note=tools.color_note, multires_note=tools.multires_note,
                 dyntopo_note=tools.dyntopo_note, place=tools.place, place_sign=tools.place_sign,
                 place_note=tools.place_note, xform=tools.xform, gizmo=tools.gizmo,
                 xform_axis=tools.xform_axis, xform_note=tools.xform_note)
    state.update(collections=menu.scene.collection_list(), collection=tools.collection,
                 window=tools.window)
    if state["page"] == COLLECTION:
        state["selected_count"] = len(menu.scene.selected())
        state["outliner"] = outliner(menu, tools)
    if state["page"] == "Settings" and menu.shortcuts is not None:
        state["settings"] = settings_actions.state(menu)
        state["file"] = dict(menu.scene.file_state(), note=tools.file_note)
    if state["page"] == "Images":
        state["files"] = menu.browser().view()
    if state["page"] == "Look":
        state["look"] = menu.scene.look_state()
        state["lens"] = menu.shortcuts.prefs.lens if menu.shortcuts is not None else "off"
    if state["page"] == "Object" and state.get("can_edit"):
        state["array"] = menu.scene.array_state()
    if state["page"] == "Modifiers" and state.get("can_edit"):
        state["modifiers"] = menu.scene.modifier_state()
    state["status"] = pages.status(state)
    return state


def voxel_view(menu):
    grid = menu.last_state.get("voxel_grid")
    if grid is None or "voxel" not in (menu.hover, menu.drag):
        return None
    return {"center": menu.sculpt.anchor or grid["center"], "origin": grid["origin"],
            "cell": grid["cell"]}
