ANCHORED = frozenset({"GRAB", "SNAKE_HOOK", "THUMB", "ELASTIC_DEFORM", "POSE", "ROTATE",
                      "BOUNDARY", "CLOTH", "NUDGE"})
DIRECTED = frozenset({"CLAY_STRIPS", "PLANE", "PINCH", "MULTIPLANE_SCRAPE", "TOPOLOGY",
                      "PAINT", "SMEAR", "DISPLACEMENT_SMEAR"})
BUILDUP = frozenset({"CLAY_THUMB"})
BUILDUP_STEPS = 10
BUILDUP_STEPS_PER_DAB = 3
BUILDUP_MAX_STEPS = 30


def follows_rope(kind):
    return kind not in ANCHORED


def needs_previous(kind):
    return kind in ANCHORED or kind in DIRECTED or kind in BUILDUP


def buildup_steps(index):
    return min(BUILDUP_MAX_STEPS, BUILDUP_STEPS + BUILDUP_STEPS_PER_DAB * index)


def points(kind, last, tip, index):
    if kind in BUILDUP:
        return [last] * (buildup_steps(index) + 1) + [tip]
    if needs_previous(kind):
        return [last, tip]
    return [tip]
