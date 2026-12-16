INTERVAL = 0.1
LOAD = 3.0
MIN_STEP = 0.25
BENIGN = ("No change (inside or bad mesh)", "Nothing to subtract here")


class Flow:
    def __init__(self, now):
        self.last = now
        self.cost = 0.0
        self.applied = 0
        self.failure = None
        self.steps = 0

    def wait(self):
        return max(INTERVAL, LOAD * self.cost)

    def due(self, now, moved, radius):
        return (self.failure is None and moved >= MIN_STEP * radius
                and now - self.last >= self.wait())

    def record(self, now, cost, done, text):
        self.last, self.cost = now, cost
        if done:
            self.applied += 1
        elif text not in BENIGN:
            self.failure = text or "Clay failed"

    def stop(self, text):
        self.failure = text
