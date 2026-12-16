CACHE = {}


def batch(volume):
    key = (volume.serial, volume.version)
    if CACHE.get("key") != key:
        position, colors = volume.shaded()
        CACHE.update(key=key, found=(position, colors, True, key))
    return CACHE["found"]
