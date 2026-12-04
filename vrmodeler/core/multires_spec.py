SIDES = (("sculpt", "Sculpt"), ("view", "View"))


def count_text(count):
    if count < 1000:
        return str(count)
    if count < 999_950:
        return f"{count / 1000:.1f}k"
    return f"{count / 1_000_000:.1f}M"


def level_text(name, level, total):
    return f"{name} {level}/{total}"


def summary(info):
    if not info["total"]:
        return f"No levels yet: {count_text(info['faces'])} faces"
    word = "level" if info["total"] == 1 else "levels"
    return f"{info['total']} {word}: {count_text(info['faces'])} faces at Sculpt"
