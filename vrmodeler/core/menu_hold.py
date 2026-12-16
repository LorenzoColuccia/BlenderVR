TAP = 0.3


class MenuHold:
    def __init__(self):
        self.held = False
        self.since = 0.0

    def press(self, now):
        self.held, self.since = True, now

    def release(self, now):
        tap = self.held and now - self.since < TAP
        self.held = False
        return tap
