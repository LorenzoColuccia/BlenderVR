from . import mathx, pages

FALLBACK_NORMAL = (0.0, -1.0, 0.0)


def billboard(anchor, head):
    normal = mathx.normalize(mathx.sub(head[0], anchor))
    if mathx.length(normal) < 0.5:
        normal = FALLBACK_NORMAL
    right = mathx.q_rotate(head[1], (1.0, 0.0, 0.0))
    right = mathx.sub(right, mathx.mul(normal, mathx.dot(right, normal)))
    if mathx.length(right) < 1e-6:
        right = mathx.cross((0.0, 0.0, 1.0), normal)
    right = mathx.normalize(right)
    return mathx.q_from_axes(right, mathx.cross(normal, right), normal)


BADGE_LIFT = 0.06


def badge_pose(anchor, head, scale):
    rot = billboard(anchor, head)
    lift = mathx.mul(mathx.q_rotate(rot, (0.0, 1.0, 0.0)), BADGE_LIFT * scale)
    return (mathx.add(anchor, lift), rot, scale)


def badge(menu, frame, hand):
    if menu.scene.sculpt_target() is None and menu.scene.edit_target() is None:
        return None
    pose = badge_pose(frame.hand(hand).grip[0], frame.head, frame.scale())
    return {"pose": pose, "text": pages.status(menu.state(False))}
