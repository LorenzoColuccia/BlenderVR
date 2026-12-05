from dataclasses import dataclass, field

from . import mathx

MOVE_TOLERANCE = 1e-4


@dataclass
class Hold:
    button: str
    items: list = field(default_factory=list)
    last_t: float = 0.0
    scaled: bool = False
    local: bool = False


def hand_pose(hand, button):
    return hand.grip if button == "squeeze" else hand.aim


def moved(scene, hold):
    return hold.scaled or any(
        not mathx.pose_close(scene.get_pose(name), start, MOVE_TOLERANCE)
        for name, _, start, _ in hold.items)


def transforms(scene, hold):
    before = [[name, list(start[0]), list(start[1]), list(scale)]
              for name, _, start, scale in hold.items]
    after = []
    for name, _, _, _ in hold.items:
        loc, rot = scene.get_pose(name)
        after.append([name, list(loc), list(rot), list(scene.get_scale(name))])
    return before, after


def commit(scene, commands, log, hold):
    if not moved(scene, hold):
        for name, _, start, _ in hold.items:
            scene.set_pose(name, start)
        return False
    before, after = transforms(scene, hold)
    if hold.local:
        commands.run("object.set_transforms", items=after)
        if log is not None:
            log.push_transforms(before, after)
    elif hold.scaled:
        commands.run("object.set_transforms", items=after)
    else:
        commands.run("object.set_poses", items=[item[:3] for item in after])
    return True
