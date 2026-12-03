import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from vrmodeler.core import frame_layout
from vrmodeler.core.collectionpage import PAGE_ROWS


def named(count, **extra):
    return [dict({"name": f"C{i}", "color": "NONE", "count": 1, "show": True, "active": False},
                 **extra) for i in range(count)]


def build(count, page="Look", collection=None, window=0, mode="OBJECT", info=None, **extra):
    state = {"mode": mode, "can_edit": True, "tool": "select", "page": page, "tabs": ("Object",),
             "collections": named(count), "collection": collection, "window": window,
             "outliner": info, "status": ""}
    state.update(extra)
    return frame_layout.layout(state)


def outliner(total=3, start=0, **extra):
    rows = [{"name": f"O{i}", "type": "MESH", "selected": i == 0, "show": True, "render": True}
            for i in range(start, min(total, start + PAGE_ROWS))]
    return dict({"name": "C0", "total": total, "start": start, "rows": rows, "show": True,
                 "active": False}, **extra)


def rail(built):
    return [i for i in built.items if i.kind == "bigtab" and not i.key.startswith("mode:")]
