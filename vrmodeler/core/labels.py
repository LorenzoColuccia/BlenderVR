def breaks(text):
    for index, char in enumerate(text):
        if char == " ":
            yield [text[:index], text[index + 1:]]
        elif char == "/" and index < len(text) - 1:
            yield [text[:index + 1], text[index + 1:]]


def split(text, width_of, room, limit=2):
    if width_of(text) <= room or limit < 2:
        return [text]
    best = None
    for parts in breaks(text):
        wide = max(width_of(part) for part in parts)
        if best is None or wide < best[0]:
            best = (wide, parts)
    return [text] if best is None else best[1]
