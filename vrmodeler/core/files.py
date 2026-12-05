import os
import string

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".tga", ".exr",
                    ".hdr")
PAGE = 12
SORTS = ("name", "newest")
MAX_ENTRIES = 5000
PATH_CHARS = 44
NAMED = (("Desktop", "Desktop"), ("Pictures", "Pictures"), ("Downloads", "Downloads"),
         ("Documents", "Documents"), ("OneDrive", "OneDrive"))
OFFLINE = 0x1000
RECALL_ON_OPEN = 0x40000
RECALL_ON_DATA_ACCESS = 0x400000
ONLINE_ONLY = OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS
MAX_THUMBNAIL_BYTES = 48 * 1024 * 1024
ONLINE_NOTICE = "Online only (OneDrive)"


def is_image(name):
    return name.lower().endswith(IMAGE_EXTENSIONS)


def online_only(info):
    return bool(getattr(info, "st_file_attributes", 0) & ONLINE_ONLY)


def online_only_path(path, stat=os.stat):
    try:
        return online_only(stat(path))
    except OSError:
        return False


def thumbnail_allowed(info):
    return not online_only(info) and info.st_size <= MAX_THUMBNAIL_BYTES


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
                folders.append(("folder", name, entry.path, 0.0))
            elif is_image(name):
                try:
                    stamp = entry.stat().st_mtime
                except OSError:
                    stamp = 0.0
                images.append(("image", name, entry.path, stamp))
            if len(folders) + len(images) >= MAX_ENTRIES:
                break
    return folders + images


def order(entries, sort):
    by_name = lambda item: item[1].casefold()
    folders = sorted((e for e in entries if e[0] == "folder"), key=by_name)
    images = sorted((e for e in entries if e[0] == "image"), key=by_name)
    if sort == "newest":
        return sorted(images, key=lambda item: -item[3]) + folders
    return folders + images


class Browser:
    def __init__(self, start, home=None, places=None, sort="name"):
        self.home = home or os.path.expanduser("~")
        self.sort = sort if sort in SORTS else "name"
        self.folder = start if start and os.path.isdir(start) else self.home
        self.page = 0
        self.entries = None
        self.error = None
        self.notice = ""
        self.places = places

    def listing(self):
        if self.entries is None:
            try:
                self.entries = order(scan(self.folder), self.sort)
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
        self.notice = ""

    def up(self):
        parent = os.path.dirname(self.folder.rstrip("\\/")) or self.folder
        if parent.endswith(":"):
            parent += "\\"
        if parent != self.folder:
            self.open(parent)

    def set_sort(self, sort):
        self.notice = ""
        if sort in SORTS and sort != self.sort:
            self.sort = sort
            self.page = 0
            if self.entries is not None:
                self.entries = order(self.entries, sort)

    def pages(self):
        return max(1, (len(self.listing()) + PAGE - 1) // PAGE)

    def turn(self, delta):
        self.notice = ""
        self.page = min(self.pages() - 1, max(0, self.page + delta))

    def visible(self):
        start = self.page * PAGE
        return self.listing()[start:start + PAGE]

    def view(self):
        visible = self.visible()
        return {"folder": short(self.folder), "entries": visible, "page": self.page,
                "sort": self.sort,
                "pages": self.pages(), "places": self.place_list(), "error": self.error,
                "notice": self.notice,
                "can_up": (os.path.dirname(self.folder.rstrip("\\/")) or self.folder) != self.folder}
