from dataclasses import dataclass

LIMIT = 512
CAPACITY = 256
SPARE = 6


def full_capacity():
    return CAPACITY


def freeze(items):
    return tuple((item[0], *(tuple(value) for value in item[1:])) for item in items)


@dataclass(frozen=True)
class Entry:
    kind: str
    steps: int = 0
    before: tuple = ()
    after: tuple = ()


class UndoLog:
    def __init__(self, limit=LIMIT, capacity=full_capacity):
        self.limit = limit
        self.capacity = capacity
        self.done = []
        self.undone = []

    def budget(self):
        return max(1, self.capacity() - SPARE)

    def add(self, entry):
        self.done.append(entry)
        self.undone.clear()
        total = sum(item.steps for item in self.done)
        budget = self.budget()
        while len(self.done) > 1 and (len(self.done) > self.limit or total > budget):
            total -= self.done.pop(0).steps

    def push(self, kind, steps):
        if steps > 0:
            self.add(Entry(kind, steps))

    def push_transforms(self, before, after):
        self.add(Entry("transforms", 0, freeze(before), freeze(after)))

    def push_values(self, before, after):
        self.add(Entry("values", 0, tuple(tuple(i) for i in before), tuple(tuple(i) for i in after)))

    def undo(self):
        if not self.done:
            return None
        entry = self.done.pop()
        self.undone.append(entry)
        return entry

    def redo(self):
        if not self.undone:
            return None
        entry = self.undone.pop()
        self.done.append(entry)
        return entry

    def plan(self, kind):
        entry = self.undo() if kind == "undo" else self.redo()
        if entry is None:
            return ("blender", 1)
        if entry.before:
            return (entry.kind, entry.before if kind == "undo" else entry.after)
        return ("blender", entry.steps)

    def last(self):
        return self.done[-1] if self.done else None
