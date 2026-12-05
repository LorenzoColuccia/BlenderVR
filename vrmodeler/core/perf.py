from collections import deque


def percentile(values, fraction):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(fraction * (len(ordered) - 1))))
    return ordered[index]


class FrameStats:
    def __init__(self, window=270, budget=0.002):
        self.intervals = deque(maxlen=window)
        self.works = deque(maxlen=window)
        self.budget = budget
        self.last_t = None
        self.frames = 0
        self.over_budget = 0

    def add(self, t, work):
        if self.last_t is not None and t > self.last_t:
            self.intervals.append(t - self.last_t)
        self.last_t = t
        self.works.append(work)
        self.frames += 1
        if work > self.budget:
            self.over_budget += 1

    def fps(self):
        if not self.intervals:
            return 0.0
        return len(self.intervals) / sum(self.intervals)

    def summary(self):
        intervals = list(self.intervals)
        works = list(self.works)
        mean = sum(intervals) / len(intervals) if intervals else 0.0
        return {
            "frames": self.frames,
            "fps": 1.0 / mean if mean > 0.0 else 0.0,
            "interval_ms_avg": mean * 1000.0,
            "interval_ms_p95": percentile(intervals, 0.95) * 1000.0,
            "interval_ms_max": max(intervals, default=0.0) * 1000.0,
            "work_ms_avg": (sum(works) / len(works) if works else 0.0) * 1000.0,
            "work_ms_max": max(works, default=0.0) * 1000.0,
            "over_budget": self.over_budget,
        }
