from .toolstate import BRUSH, MODE_TOOLS, SHAPE, SHAPE_KINDS, SHAPE_SIGNS


def next_tool(tools):
    names = MODE_TOOLS.get(tools.mode, ())
    if names:
        tools.choose(names[(names.index(tools.tool) + 1) % len(names)]
                     if tools.tool in names else names[0])


def shape_action(tools, action):
    if tools.mode != "SCULPT":
        return
    if action == "shape_tool":
        tools.choose(BRUSH if tools.tool == SHAPE else SHAPE)
    elif action == "shape_sign":
        tools.sign = SHAPE_SIGNS[1 - SHAPE_SIGNS.index(tools.sign)]
    else:
        tools.shape = SHAPE_KINDS[1 - SHAPE_KINDS.index(tools.shape)]
