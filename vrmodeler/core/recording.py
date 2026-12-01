import gzip
import json
import zlib
from dataclasses import dataclass, field

from .inputs import Frame, Hand

VERSION = 2
FLUSH_EVERY = 90


def _r(values, digits=5):
    return [round(v, digits) for v in values]


def _pose(p):
    return [_r(p[0], 6), _r(p[1], 7)]


def hand_to_dict(hand):
    return {
        "g": _pose(hand.grip),
        "a": _pose(hand.aim),
        "v": _r((hand.trigger, hand.squeeze, hand.a, hand.b, hand.stick_click), 3),
        "s": _r(hand.stick, 3),
        "on": 1 if hand.active else 0,
    }


def hand_from_dict(d):
    trigger, squeeze, a, b, stick_click = d["v"]
    return Hand(
        (tuple(d["g"][0]), tuple(d["g"][1])),
        (tuple(d["a"][0]), tuple(d["a"][1])),
        trigger, squeeze, a, b, stick_click, tuple(d["s"]), bool(d["on"]),
    )


def frame_to_dict(frame):
    data = {
        "t": round(frame.t, 6),
        "h": _pose(frame.head),
        "l": hand_to_dict(frame.left),
        "r": hand_to_dict(frame.right),
    }
    if frame.nav is not None:
        data["n"] = _pose(frame.nav[:2]) + [round(frame.nav[2], 7)]
    return data


def frame_from_dict(d):
    head = (tuple(d["h"][0]), tuple(d["h"][1]))
    nav = None
    if "n" in d:
        nav = (tuple(d["n"][0]), tuple(d["n"][1]), d["n"][2])
    return Frame(d["t"], head, hand_from_dict(d["l"]), hand_from_dict(d["r"]), nav)


class Recorder:
    def __init__(self, path, header):
        self.path = path
        self.file = gzip.open(path, "wt", encoding="utf-8")
        self.last_t = 0.0
        self.pending = 0
        self.lines = 0
        self.write({"k": "header", "version": VERSION, **header})

    def write(self, data):
        if self.file is None:
            return
        self.file.write(json.dumps(data, separators=(",", ":")) + "\n")
        self.lines += 1
        self.pending += 1
        if self.pending >= FLUSH_EVERY:
            self.flush()

    def flush(self):
        if self.file is not None:
            self.file.flush()
            self.pending = 0

    def frame(self, frame, work):
        self.last_t = frame.t
        self.write({"k": "f", **frame_to_dict(frame), "w": round(work * 1000.0, 3)})

    def command(self, record):
        self.write({"k": "c", "t": round(self.last_t, 6), **record})

    def note(self, kind, data):
        self.write({"k": kind, "t": round(self.last_t, 6), **data})

    def error(self, text):
        self.note("e", {"text": text})
        self.flush()

    def close(self):
        if self.file is not None:
            self.file.close()
            self.file = None


@dataclass
class Recording:
    header: dict = field(default_factory=dict)
    frames: list = field(default_factory=list)
    works: list = field(default_factory=list)
    commands: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    truncated: bool = False


def _lines(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        try:
            for line in f:
                yield line
        except (EOFError, zlib.error, gzip.BadGzipFile):
            yield None


def read(path):
    rec = Recording()
    for line in _lines(path):
        if line is None:
            rec.truncated = True
            break
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            rec.truncated = True
            break
        kind = data.pop("k", None)
        if kind == "header":
            rec.header = data
        elif kind == "f":
            rec.works.append(data.pop("w", 0.0))
            rec.frames.append(frame_from_dict(data))
        elif kind == "c":
            rec.commands.append(data)
        elif kind == "e":
            rec.errors.append(data)
        else:
            rec.notes.append({"k": kind, **data})
    return rec
