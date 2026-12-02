from . import mathx

PALM = (1.0, 0.0, 0.0)
BACK = (-1.0, 0.0, 0.0)
SIDE = (0.0, -1.0, 0.0)
FALLBACK_NORMAL = (0.0, -1.0, 0.0)
PANEL_OUT = 0.07
SHOW_FACING = 0.6
HIDE_FACING = 0.3
SHOW_GAZE = 0.82
HIDE_GAZE = 0.6
DWELL = 0.2
GRACE = 0.25


def facing(hand, head, axis=BACK):
    to_head = mathx.normalize(mathx.sub(head[0], hand.grip[0]))
    return mathx.dot(mathx.q_rotate(hand.grip[1], axis), to_head)


def looking_at(hand, head):
    to_hand = mathx.normalize(mathx.sub(hand.grip[0], head[0]))
    return mathx.dot(mathx.pose_forward(head), to_hand)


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


def watch_pose(grip, head, height, scale):
    back = mathx.q_rotate(grip[1], BACK)
    anchor = mathx.add(grip[0], mathx.mul(back, PANEL_OUT * scale))
    normal = mathx.normalize(mathx.sub(head[0], anchor))
    if mathx.length(normal) < 0.5:
        normal = back
    right = mathx.q_rotate(grip[1], SIDE)
    right = mathx.sub(right, mathx.mul(normal, mathx.dot(right, normal)))
    if mathx.length(right) < 1e-6:
        return (anchor, billboard(anchor, head), scale)
    right = mathx.normalize(right)
    up = mathx.cross(normal, right)
    rot = mathx.q_from_axes(right, up, normal)
    return (mathx.add(anchor, mathx.mul(up, height * 0.5 * scale)), rot, scale)


class WatchGesture:
    def __init__(self):
        self.shown = False
        self.since = None

    def update(self, hand, head, t, blocked=False):
        shown = self.shown
        if not hand.active or blocked:
            self.shown, self.since = False, None
            return False
        ok = (facing(hand, head) > (HIDE_FACING if shown else SHOW_FACING)
              and looking_at(hand, head) > (HIDE_GAZE if shown else SHOW_GAZE))
        if ok == shown:
            self.since = None
            return shown
        if self.since is None:
            self.since = t
        if t - self.since >= (GRACE if shown else DWELL):
            self.shown, self.since = ok, None
        return self.shown
