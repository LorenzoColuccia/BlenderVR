import hashlib
import os
import queue
import tempfile
import threading
import time

import bpy
import gpu
import numpy as np

from ..core import files

SIZE = 128
TEXTURES_PER_FRAME = 3
MAX_TEXTURES = 96
DECODE_GAP = 0.12
CACHE = {"textures": {}, "ready": {}, "pending": set(), "decode": [], "budget": 0,
         "folder": None, "thread": None, "last": 0.0, "failed": set()}
LOCK = threading.Lock()
REQUESTS = queue.Queue()


def folder():
    if CACHE["folder"] is None:
        try:
            base = bpy.utils.extension_path_user(__package__.rsplit(".", 1)[0], path="thumbs",
                                                 create=True)
        except (AttributeError, ValueError, RuntimeError, TypeError):
            base = os.path.join(tempfile.gettempdir(), "vrmodeler-thumbs")
        os.makedirs(base, exist_ok=True)
        CACHE["folder"] = base
    return CACHE["folder"]


def inspect(path):
    try:
        info = os.stat(path)
    except OSError:
        return None, None
    key = f"{path}|{info.st_mtime_ns}|{info.st_size}".encode("utf-8", "replace")
    return os.path.join(folder(), hashlib.sha1(key).hexdigest() + ".npy"), info


def load_cached(stored):
    if stored is None or not os.path.exists(stored):
        return None
    try:
        return np.load(stored, allow_pickle=False)
    except (OSError, ValueError):
        return None


def worker():
    while True:
        path = REQUESTS.get()
        if path is None:
            return
        stored, info = inspect(path)
        pixels = load_cached(stored)
        with LOCK:
            if pixels is not None:
                CACHE["ready"][path] = pixels
            elif stored is not None and files.thumbnail_allowed(info):
                CACHE["decode"].append((path, stored))
            else:
                CACHE["failed"].add(path)


def request(path):
    if CACHE["thread"] is None or not CACHE["thread"].is_alive():
        CACHE["thread"] = threading.Thread(target=worker, name="vrm-thumbs", daemon=True)
        CACHE["thread"].start()
    CACHE["pending"].add(path)
    REQUESTS.put(path)


def shrink(path):
    image = bpy.data.images.load(path, check_existing=False)
    try:
        width, height = image.size
        if width <= 0 or height <= 0:
            return None
        scale = SIZE / max(width, height)
        target = (max(1, round(width * scale)), max(1, round(height * scale)))
        image.scale(*target)
        flat = np.empty(target[0] * target[1] * 4, dtype=np.float32)
        image.pixels.foreach_get(flat)
    finally:
        bpy.data.images.remove(image)
    square = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    pixels = (np.clip(flat.reshape(target[1], target[0], 4), 0.0, 1.0) * 255.0).astype(np.uint8)
    top = (SIZE - target[1]) // 2
    left = (SIZE - target[0]) // 2
    square[top:top + target[1], left:left + target[0]] = pixels
    return square


def pump():
    now = time.perf_counter()
    if now - CACHE["last"] < DECODE_GAP:
        return
    with LOCK:
        job = CACHE["decode"].pop(0) if CACHE["decode"] else None
    if job is None:
        return
    CACHE["last"] = now
    path, stored = job
    try:
        pixels = shrink(path)
    except (RuntimeError, ValueError):
        pixels = None
    with LOCK:
        if pixels is None:
            CACHE["failed"].add(path)
        else:
            CACHE["ready"][path] = pixels
    if pixels is not None:
        try:
            np.save(stored, pixels, allow_pickle=False)
        except OSError:
            pass
    CACHE["last"] = time.perf_counter()


def new_frame():
    CACHE["budget"] = TEXTURES_PER_FRAME


def texture(path):
    textures = CACHE["textures"]
    if path in textures:
        return textures[path]
    if path in CACHE["failed"]:
        return None
    with LOCK:
        pixels = CACHE["ready"].pop(path, None)
    if pixels is None:
        if path not in CACHE["pending"]:
            request(path)
        return None
    if CACHE["budget"] <= 0:
        with LOCK:
            CACHE["ready"][path] = pixels
        return None
    CACHE["budget"] -= 1
    data = (pixels.astype(np.float32) / 255.0).ravel()
    made = gpu.types.GPUTexture((SIZE, SIZE), format="RGBA16F",
                                data=gpu.types.Buffer("FLOAT", data.size, data))
    if len(textures) >= MAX_TEXTURES:
        oldest = next(iter(textures))
        del textures[oldest]
        CACHE["pending"].discard(oldest)
    textures[path] = made
    return made


def stop():
    thread = CACHE["thread"]
    if thread is not None and thread.is_alive():
        REQUESTS.put(None)
    CACHE["thread"] = None
