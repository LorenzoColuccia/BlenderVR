import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from vrmodeler.core import frame_layout, placement, start_view
from vrmodeler.core.toolstate import MODE_TABS, UTILITIES

FILES = {"folder": "C:\\", "page": 0, "pages": 1, "error": None, "can_up": False,
         "sort": "name", "places": [("Home", "")], "entries": []}
SETTINGS = {"shortcuts": {}, "outline": "corners", "status": False, "hints": True, "distance": 0.3, "axes": False, "halo": True,
            "choosing": None,
            "capture": None, "assigned": None, "placing": False, "placement": placement.DEFAULTS,
            "start": start_view.DEFAULTS, "volume": {"on": False, "cell": 0.006}}
SCULPT = {"mode": "SCULPT", "tool": "brush", "brush": "Draw", "radius": 0.04, "strength": 0.5,
          "direction": "ADD", "mirror": (False, False, False), "can_edit": True, "voxel": 0.005}


def build(mode, page, **extra):
    base = SCULPT if mode == "SCULPT" else {"mode": mode, "can_edit": True, "tool": "select"}
    state = dict(base, page=page, tabs=MODE_TABS[mode], files=FILES, status="status",
                 settings=SETTINGS, **extra)
    return frame_layout.layout(state)


def by_key(built):
    return {item.key: item for item in built.items}


def titles(built):
    return [item.label for item in built.items if item.kind == "title"]


def cards(built):
    return [rect for name, rect in built.regions if name == "card"]


def every_page():
    for mode in MODE_TABS:
        for page in MODE_TABS[mode] + UTILITIES:
            yield mode, page, build(mode, page)
