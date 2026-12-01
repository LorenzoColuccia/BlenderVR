import traceback

from .perf import FrameStats
from .session import Session


class ReplayFeed:
    def __init__(self, frames, realtime=True):
        self.frames = list(frames)
        self.realtime = realtime
        self.index = 0
        self.start_wall = None

    @property
    def finished(self):
        return self.index >= len(self.frames)

    def next_frame(self, now):
        if self.finished:
            return None
        frame = self.frames[self.index]
        if self.realtime:
            if self.start_wall is None:
                self.start_wall = now
            if frame.t - self.frames[0].t > now - self.start_wall:
                return None
        self.index += 1
        return frame

    def progress(self):
        if not self.frames:
            return 1.0
        return self.index / len(self.frames)


def run(recording, scene, haptics=None):
    session = Session(scene, haptics=haptics)
    for frame in recording.frames:
        try:
            session.step(frame)
        except Exception:
            if not session.fail(traceback.format_exc()):
                break
    session.close(commit=True)
    return session


def summary(session):
    return {
        "frames": session.stats.frames,
        "commands": list(session.commands.history),
        "errors": session.errors,
        "last_error": session.last_error,
    }


def recorded_stats(recording):
    stats = FrameStats()
    for frame, work in zip(recording.frames, recording.works):
        stats.add(frame.t, work / 1000.0)
    return stats.summary()
