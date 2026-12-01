LIMIT = 512


class UndoLog:
    def __init__(self, limit=LIMIT):
        self.limit = limit
        self.done = []
        self.undone = []

    def push(self, kind, steps):
        if steps <= 0:
            return
        self.done.append((kind, steps))
        self.undone.clear()
        if len(self.done) > self.limit:
            del self.done[0]

    def undo_steps(self):
        if not self.done:
            return 1
        entry = self.done.pop()
        self.undone.append(entry)
        return entry[1]

    def redo_steps(self):
        if not self.undone:
            return 1
        entry = self.undone.pop()
        self.done.append(entry)
        return entry[1]

    def last(self):
        return self.done[-1] if self.done else None
