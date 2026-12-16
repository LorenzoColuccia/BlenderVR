import math

from . import mathx

AMBIENT = 0.45
LIGHT = mathx.normalize((0.3, -0.4, 0.85))
BODY_RGB = (0.7, 0.73, 0.8)
BUTTON_RGB = (0.2, 0.22, 0.28)
STICK_RGB = (0.12, 0.13, 0.17)
ON_RGB = (1.0, 0.75, 0.2)
BODY = {"radius": 0.034, "base": 0.012, "height": 0.012, "at": (0.0, -0.022), "segments": 16}
BUTTONS = (("a", 0.014, -0.004), ("b", 0.005, -0.019))
BUTTON = {"radius": 0.0065, "height": 0.006, "pressed": 0.0025, "segments": 8}
STICK = {"radius": 0.011, "height": 0.011, "pressed": 0.007, "at": (-0.008, 0.008), "tilt": 0.45,
         "segments": 10, "dead": 0.15}
RINGS = {}


def ring(count):
    if count not in RINGS:
        RINGS[count] = [(math.cos(2.0 * math.pi * i / count), math.sin(2.0 * math.pi * i / count))
                        for i in range(count)]
    return RINGS[count]


def perpendicular(axis):
    helper = (1.0, 0.0, 0.0) if abs(axis[0]) < 0.9 else (0.0, 1.0, 0.0)
    first = mathx.normalize(mathx.cross(axis, helper))
    return first, mathx.cross(axis, first)


def cylinder(base, axis, radius, height, count):
    first, second = perpendicular(axis)
    top = mathx.add(base, mathx.mul(axis, height))
    offsets = [mathx.add(mathx.mul(first, radius * c), mathx.mul(second, radius * s))
               for c, s in ring(count)]
    vertices = [base, top] + [mathx.add(base, o) for o in offsets] + [mathx.add(top, o) for o in offsets]
    faces = []
    for i in range(count):
        j = (i + 1) % count
        lower, upper = 2 + i, 2 + count + i
        lower_next, upper_next = 2 + j, 2 + count + j
        side = mathx.normalize(mathx.add(offsets[i], offsets[j]))
        faces += [(lower, lower_next, upper_next, side), (lower, upper_next, upper, side),
                  (1, upper, upper_next, axis), (0, lower_next, lower, mathx.mul(axis, -1.0))]
    return vertices, faces


def pressed(value):
    return value > 0.5


def button_parts(hand, sign):
    parts = []
    top = BODY["base"] + BODY["height"]
    for name, x, z in BUTTONS:
        down = pressed(getattr(hand, name))
        height = BUTTON["pressed"] if down else BUTTON["height"]
        base = (BODY["at"][0] + sign * x, top, BODY["at"][1] + z)
        parts.append((cylinder(base, (0.0, 1.0, 0.0), BUTTON["radius"], height, BUTTON["segments"]),
                      ON_RGB if down else BUTTON_RGB))
    return parts


def stick_part(hand, sign):
    x, y = hand.stick
    push = math.hypot(x, y)
    tilt = STICK["tilt"] * min(1.0, push) if push > STICK["dead"] else 0.0
    axis = (0.0, 1.0, 0.0)
    if tilt > 0.0:
        axis = (math.sin(tilt) * x / push, math.cos(tilt), -math.sin(tilt) * y / push)
    down = pressed(hand.stick_click)
    height = STICK["pressed"] if down else STICK["height"]
    base = (BODY["at"][0] + sign * STICK["at"][0], BODY["base"] + BODY["height"],
            BODY["at"][1] + STICK["at"][1])
    return (cylinder(base, axis, STICK["radius"], height, STICK["segments"]),
            ON_RGB if tilt > 0.0 or down else STICK_RGB)


def parts(hand, side):
    sign = 1.0 if side == "right" else -1.0
    base = (BODY["at"][0], BODY["base"], BODY["at"][1])
    body = cylinder(base, (0.0, 1.0, 0.0), BODY["radius"], BODY["height"], BODY["segments"])
    return [(body, BODY_RGB)] + button_parts(hand, sign) + [stick_part(hand, sign)]


def batch(hand, side, scale=1.0):
    origin, rotation = hand.grip
    columns = [mathx.q_rotate(rotation, axis) for axis in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                                                           (0.0, 0.0, 1.0))]
    light = tuple(mathx.dot(LIGHT, column) for column in columns)
    positions, colors = [], []
    for (vertices, faces), rgb in parts(hand, side):
        world = [mathx.add(origin, mathx.mul(mathx.add(mathx.add(mathx.mul(columns[0], x),
                                                                 mathx.mul(columns[1], y)),
                                                       mathx.mul(columns[2], z)), scale))
                 for x, y, z in vertices]
        for a, b, c, normal in faces:
            shade = AMBIENT + (1.0 - AMBIENT) * max(0.0, mathx.dot(normal, light))
            color = (rgb[0] * shade, rgb[1] * shade, rgb[2] * shade, 1.0)
            positions += [world[a], world[b], world[c]]
            colors += [color, color, color]
    return positions, colors, True
