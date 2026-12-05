from collections import deque
from dataclasses import dataclass


class CommandError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Spec:
    name: str
    run: object
    params: tuple
    label: str
    undoable: bool


class Commands:
    def __init__(self, scene, history=500):
        self.scene = scene
        self.specs = {}
        self.listeners = []
        self.undo_listeners = []
        self.history = deque(maxlen=history)

    def register(self, name, run, params=(), label=None, undoable=True):
        if name in self.specs:
            raise CommandError(f"command already registered: {name}")
        self.specs[name] = Spec(name, run, tuple(params), label or name, undoable)

    def names(self):
        return sorted(self.specs)

    def check(self, command, params):
        spec = self.specs.get(command)
        if spec is None:
            raise CommandError(f"unknown command: {command}")
        missing = [p for p in spec.params if p not in params]
        extra = [p for p in params if p not in spec.params]
        if missing or extra:
            raise CommandError(f"{command}: missing {missing}, unexpected {extra}")
        return spec

    def run(self, command, /, **params):
        spec = self.check(command, params)
        result = spec.run(self.scene, **params)
        if spec.undoable and self.scene.undo_push(spec.label):
            for listener in list(self.undo_listeners):
                listener(spec.label)
        record = {"name": command, "params": params}
        self.history.append(record)
        for listener in list(self.listeners):
            listener(record)
        return result


def parents_first(scene, items):
    return sorted(items, key=lambda item: scene.depth(item[0]))


def set_poses(scene, items):
    for name, loc, rot in parents_first(scene, items):
        scene.set_pose(name, (tuple(loc), tuple(rot)))


def set_transforms(scene, items):
    for name, loc, rot, scale in parents_first(scene, items):
        scene.set_transform(name, tuple(loc), tuple(rot), tuple(scale))


def select_only(scene, name):
    scene.select_only(name)


def select_none(scene):
    scene.deselect_all()


def register_builtin(commands):
    commands.register("object.set_poses", set_poses, params=("items",), label="VR Move")
    commands.register("object.set_transforms", set_transforms, params=("items",),
                      label="VR Transform")
    commands.register("select.only", select_only, params=("name",), label="VR Select")
    commands.register("select.none", select_none, label="VR Deselect")
