from . import mathx

PALM = (1.0, 0.0, 0.0)
FALLBACK_NORMAL = (0.0, -1.0, 0.0)


def facing(hand, head):
    to_head = mathx.normalize(mathx.sub(head[0], hand.grip[0]))
    return mathx.dot(mathx.q_rotate(hand.grip[1], PALM), to_head)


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
