import os
import re

VERSION = re.compile(r"^(?P<stem>.+?)_(?P<number>\d{3,})$")
UNSAFE = re.compile(r"[^\w\-. ]+")
DEFAULT_STEM = "model"
FOLDER_NAME = "VR Modeler"
EXTENSIONS = {"stl": ".stl", "glb": ".glb", "obj": ".obj"}


def stem_of(path):
    return os.path.splitext(os.path.basename(path))[0]


def split_version(stem):
    found = VERSION.match(stem)
    return (found.group("stem"), int(found.group("number"))) if found else (stem, 0)


def clean(name):
    return UNSAFE.sub("_", name).strip(" .") or DEFAULT_STEM


def unique(folder, stem, extension, exists=os.path.exists):
    path = os.path.join(folder, stem + extension)
    count = 0
    while exists(path):
        count += 1
        path = os.path.join(folder, f"{stem}_{count:03d}{extension}")
    return path


def next_version(path, exists=os.path.exists):
    folder, name = os.path.split(path)
    stem, extension = os.path.splitext(name)
    base, number = split_version(stem)
    count = number
    while True:
        count += 1
        candidate = os.path.join(folder, f"{base}_{count:03d}{extension}")
        if not exists(candidate):
            return candidate


def default_folder(home, isdir=os.path.isdir):
    documents = os.path.join(home, "Documents")
    return os.path.join(documents if isdir(documents) else home, FOLDER_NAME)


def export_stem(blend_path, names):
    stem = stem_of(blend_path) if blend_path else DEFAULT_STEM
    return f"{stem}_{clean(names[0])}" if len(names) == 1 else stem
