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


PANEL_IN_GRIP = mathx.q_from_axes((0.0, -1.0, 0.0), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0))
PANEL_OUT = 0.07


def anchored(grip, height, scale):
    rot = mathx.q_normalize(mathx.q_mul(grip[1], PANEL_IN_GRIP))
    out = mathx.mul(mathx.q_rotate(rot, (0.0, 0.0, 1.0)), PANEL_OUT * scale)
    up = mathx.mul(mathx.q_rotate(rot, (0.0, 1.0, 0.0)), height * 0.5 * scale)
    return (mathx.add(grip[0], mathx.add(out, up)), rot, scale)


BADGE_LIFT = 0.06
BALL_RADIUS = 0.05


def badge_pose(anchor, head, scale):
    rot = billboard(anchor, head)
    lift = mathx.mul(mathx.q_rotate(rot, (0.0, 1.0, 0.0)), BADGE_LIFT * scale)
    return (mathx.add(anchor, lift), rot, scale)
BALL_REACH = 3.0


def points_at(aim, center, scale):
    direction = mathx.pose_forward(aim)
    along = mathx.dot(mathx.sub(center, aim[0]), direction)
    if along <= 0.0 or along > BALL_REACH * scale:
        return False
    closest = mathx.add(aim[0], mathx.mul(direction, along))
    return mathx.distance(closest, center) <= BALL_RADIUS * scale


class BallToggle:
    def __init__(self):
        self.on = False
        self.at = None

    def update(self, hand, pointer, panel_point, scale):
        was = self.on
        blocked = panel_point is not None and (mathx.distance(pointer.aim[0], panel_point)
                                               < mathx.distance(pointer.aim[0], hand.grip[0]))
        self.on = (hand.active and pointer.active and not blocked
                   and points_at(pointer.aim, hand.grip[0], scale))
        self.at = (hand.grip[0], BALL_RADIUS * scale) if self.on else None
        return self.on and not was

    def take(self, events, side):
        if not self.on:
            return events, False
        rest, pressed = [], False
        for event in events:
            if event.hand == side and event.button == "trigger":
                pressed = pressed or event.pressed
                continue
            rest.append(event)
        return rest, pressed


SIDE_GAP = 0.04
MIN_DISTANCE = 0.5


def beside(grip, head, height, width, scale):
    rot = billboard(grip[0], head)
    right = mathx.q_rotate(rot, (1.0, 0.0, 0.0))
    center = mathx.add(grip[0], mathx.mul(right, (width / 2.0 + SIDE_GAP) * scale))
    offset = mathx.sub(center, head[0])
    if mathx.length(offset) < MIN_DISTANCE * scale:
        center = mathx.add(head[0], mathx.mul(mathx.normalize(offset), MIN_DISTANCE * scale))
    rot = billboard(center, head)
    up = mathx.q_rotate(rot, (0.0, 1.0, 0.0))
    return (mathx.add(center, mathx.mul(up, height * 0.5 * scale)), rot, scale)
