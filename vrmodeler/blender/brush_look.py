SIGNED = frozenset({"BLOB", "CLAY", "CLAY_STRIPS", "CREASE", "DRAW", "DRAW_SHARP", "INFLATE", "LAYER"})
ADDS = frozenset({"ADD", "INFLATE"})
SUBTRACTS = frozenset({"SUBTRACT", "DEFLATE"})
NOTHING = {"sign": None, "strength": None}


def sign(brush):
    if brush.sculpt_brush_type not in SIGNED:
        return None
    if brush.direction in ADDS:
        return "add"
    return "subtract" if brush.direction in SUBTRACTS else None


def look(settings):
    brush = settings.brush()
    if brush is None:
        return dict(NOTHING)
    return {"sign": sign(brush), "strength": settings.strength_owner().strength}
