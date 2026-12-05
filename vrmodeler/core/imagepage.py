from .panel import ROW, TILE, cell, glyph

COLUMNS = 4


def tile(index, entry):
    kind, name, path = entry[:3]
    icon = ("glyph", "folder") if kind == "folder" else ("thumb", path)
    return cell(f"file:{index}", name, "tile", icon=icon)


def rows(rows_, state):
    files = state.get("files")
    if not files:
        return
    sort = files.get("sort", "name")
    rows_.row([glyph("files:up", "up", enabled=files["can_up"]),
               cell("path", files["folder"], "heading", weight=5.0),
               cell("sort:name", "A-Z", "toggle", on=sort == "name", weight=1.1),
               cell("sort:newest", "Newest", "toggle", on=sort == "newest", weight=1.5)])
    rows_.grid([cell(f"place:{i}", label) for i, (label, _) in enumerate(files["places"])],
               ROW * 0.9, COLUMNS + 1)
    if files["error"]:
        rows_.row([cell("error", "Cannot open: " + files["error"], "label")])
    elif not files["entries"]:
        rows_.row([cell("empty", "No folders or images here", "label")])
    rows_.grid([tile(i, entry) for i, entry in enumerate(files["entries"])], TILE * 1.25,
               COLUMNS)
    rows_.row([glyph("files:prev", "left", enabled=files["page"] > 0),
               cell("pageinfo", files.get("notice") or f"Page {files['page'] + 1} / {files['pages']}",
                    "label", weight=4.0),
               glyph("files:next", "right", enabled=files["page"] + 1 < files["pages"])])
