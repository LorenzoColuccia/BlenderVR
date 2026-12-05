from .panel import ROW, cell, glyph

COLUMNS = 4
FILE_TILE = 0.044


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
               cell("path", files["folder"], "field", weight=5.0),
               cell("sort:name", "A-Z", "toggle", on=sort == "name", weight=1.1),
               cell("sort:newest", "Newest", "toggle", on=sort == "newest", weight=1.5)])
    rows_.card("Places")
    rows_.grid([cell(f"place:{i}", label) for i, (label, _) in enumerate(files["places"])],
               ROW, COLUMNS)
    rows_.card("Files")
    if files["error"]:
        rows_.row([cell("error", "Cannot open: " + files["error"], "label")])
    elif not files["entries"]:
        rows_.row([cell("empty", "No folders or images here", "label")])
    rows_.grid([tile(i, entry) for i, entry in enumerate(files["entries"])], FILE_TILE, COLUMNS)
    rows_.end()
    rows_.row([glyph("files:prev", "left", enabled=files["page"] > 0),
               cell("pageinfo", files.get("notice") or f"Page {files['page'] + 1} / {files['pages']}",
                    "label", weight=4.0),
               glyph("files:next", "right", enabled=files["page"] + 1 < files["pages"])])
