import os
import string

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".tga", ".exr",
                    ".hdr")
PAGE = 12
MAX_ENTRIES = 5000
PATH_CHARS = 44
NAMED = (("Desktop", "Desktop"), ("Pictures", "Pictures"), ("Downloads", "Downloads"),
         ("Documents", "Documents"), ("OneDrive", "OneDrive"))


def is_image(name):
    return name.lower().endswith(IMAGE_EXTENSIONS)


def drives(isdir):
    listed = getattr(os, "listdrives", None)
    if listed is not None:
        try:
            return list(listed())
        except OSError:
            pass
    return [f"{d}:\\" for d in string.ascii_uppercase if isdir(f"{d}:\\")]


def find_places(home, isdir=os.path.isdir, windows=os.name == "nt"):
    found = [("Home", home)]
    found += [(label, os.path.join(home, folder)) for label, folder in NAMED
              if isdir(os.path.join(home, folder))]
    if windows:
        found += [(root.rstrip("\\"), root) for root in drives(isdir)]
    return found


def short(path):
    return path if len(path) <= PATH_CHARS else "..." + path[-(PATH_CHARS - 3):]


def scan(folder):
    folders, images = [], []
    with os.scandir(folder) as found:
        for entry in found:
            name = entry.name
            if name.startswith((".", "$")):
                continue
            try:
                directory = entry.is_dir()
            except OSError:
                continue
            if directory:
                folders.append(("folder", name, entry.path))
            elif is_image(name):
                images.append(("image", name, entry.path))
            if len(folders) + len(images) >= MAX_ENTRIES:
                break
    key = lambda item: item[1].casefold()
    return sorted(folders, key=key) + sorted(images, key=key)


class Browser:
    def __init__(self, start, home=None, places=None):
        self.home = home or os.path.expanduser("~")
        self.folder = start if start and os.path.isdir(start) else self.home
        self.page = 0
        self.entries = None
        self.error = None
        self.places = places

    def listing(self):
        if self.entries is None:
            try:
                self.entries = scan(self.folder)
                self.error = None
            except OSError as error:
                self.entries = []
                self.error = error.strerror or type(error).__name__
        return self.entries

    def place_list(self):
        if self.places is None:
            self.places = find_places(self.home)
        return self.places

    def open(self, folder):
        self.folder = folder
        self.page = 0
        self.entries = None

    def up(self):
        parent = os.path.dirname(self.folder.rstrip("\\/")) or self.folder
        if parent.endswith(":"):
            parent += "\\"
        if parent != self.folder:
            self.open(parent)

    def pages(self):
        return max(1, (len(self.listing()) + PAGE - 1) // PAGE)

    def turn(self, delta):
        self.page = min(self.pages() - 1, max(0, self.page + delta))

    def visible(self):
        start = self.page * PAGE
        return self.listing()[start:start + PAGE]

    def view(self):
        visible = self.visible()
        return {"folder": short(self.folder), "entries": visible, "page": self.page,
                "pages": self.pages(), "places": self.place_list(), "error": self.error,
                "can_up": (os.path.dirname(self.folder.rstrip("\\/")) or self.folder) != self.folder}
