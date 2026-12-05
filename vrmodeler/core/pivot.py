from . import mathx, xform_math

COLOR = (1.0, 0.85, 0.2, 0.9)
SIZE = 0.08


def view_pivot(scene):
    names = scene.selected()
    if not names:
        target = scene.sculpt_target() or scene.edit_target()
        names = [target] if target else []
    if not names:
        return mathx.ORIGIN
    return xform_math.center([scene.get_pose(name)[0] for name in names])


def segments(item):
    point, size = item["point"], item["size"]
    out = []
    for axis in xform_math.AXES.values():
        reach = mathx.mul(axis, size)
        out.append((COLOR, [mathx.sub(point, reach), mathx.add(point, reach)], False))
    return out
