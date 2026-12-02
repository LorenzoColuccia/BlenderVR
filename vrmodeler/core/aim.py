from . import mathx, panel

MARGIN = 0.003


def cast(pose, hand):
    if not hand.active:
        return None, None
    origin, rot, scale = pose
    start = hand.aim[0]
    direction = mathx.pose_forward(hand.aim)
    normal = mathx.q_rotate(rot, (0.0, 0.0, 1.0))
    denom = mathx.dot(direction, normal)
    if abs(denom) <= 1e-6:
        return None, None
    t = mathx.dot(mathx.sub(origin, start), normal) / denom
    if t <= 0.0:
        return None, None
    point = mathx.add(start, mathx.mul(direction, t))
    local = mathx.mul(mathx.q_rotate(mathx.q_conj(rot), mathx.sub(point, origin)), 1.0 / scale)
    return point, local


def grown(rect, margin):
    return (rect[0] - margin, rect[1] - margin, rect[2] + margin, rect[3] + margin)


def pick(items, local, current):
    if local is None:
        return None
    held = next((item for item in items if item.key == current), None) if current else None
    if held is not None and held.enabled and panel.inside(grown(held.rect, MARGIN), local):
        return current
    item = panel.hit(items, local)
    return item.key if item is not None and item.enabled else None
