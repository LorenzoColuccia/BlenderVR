def item(tool, side, center):
    found = {"side": side, "center": center, "normal": tool.normals[side],
             "radius": tool.world_radius(), "state": tool.state(side),
             "invert": tool.stroke_mode() == "INVERT"}
    if side in tool.pulls:
        found["pull"] = tool.pulls[side]
    return found


def build(tool):
    if not tool.centers:
        return {"brushes": [], "balls": [], "sculpt": None}
    look = tool.scene.brush_look()
    radius = tool.world_radius()
    return {
        "brushes": [dict(item(tool, side, center), **look) for side, center in tool.centers.items()],
        "balls": [{"side": side, "center": center, "radius": radius, "state": tool.state(side)}
                  for side, center in tool.centers.items()],
        "sculpt": {"radius_cm": tool.radius * 100.0, "strokes": tool.stroke_count,
                   "dabs": tool.total_dabs, "failed": tool.total_failed},
    }
