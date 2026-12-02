from .inputs import HANDS

ANALOG = ("squeeze",)
RISE_RATE = 0.5
MAX_BASE = 0.6
MAX_STEP = 0.1


class Calibration:
    def __init__(self):
        self.base = {(side, name): 0.0 for side in HANDS for name in ANALOG}
        self.last_t = None

    def apply(self, frame, is_down):
        dt = 0.0 if self.last_t is None else min(MAX_STEP, max(0.0, frame.t - self.last_t))
        self.last_t = frame.t
        out = frame.copy()
        for side in HANDS:
            hand = out.hand(side)
            if not hand.active:
                continue
            for name in ANALOG:
                raw = getattr(hand, name)
                base = self.base[(side, name)]
                if raw < base:
                    base = raw
                elif not is_down(side, name):
                    base += (raw - base) * min(1.0, RISE_RATE * dt)
                base = min(base, MAX_BASE)
                self.base[(side, name)] = base
                setattr(hand, name, min(1.0, max(0.0, (raw - base) / (1.0 - base))))
        return out
