from . import files, mathx

IMAGE_DISTANCE = 0.5
IMAGE_SIZE = 0.3
UP = (0.0, 0.0, 1.0)


def facing(head, distance):
    forward = mathx.pose_forward(head)
    flat = (forward[0], forward[1], 0.0)
    if mathx.length(flat) < 1e-3:
        flat = mathx.q_rotate(head[1], (0.0, 1.0, 0.0))
        flat = (flat[0], flat[1], 0.0)
    flat = mathx.normalize(flat)
    location = mathx.add(head[0], mathx.mul(flat, distance))
    normal = mathx.mul(flat, -1.0)
    right = mathx.cross(UP, normal)
    return location, mathx.q_from_axes(right, UP, normal)


def on_files(menu, name, item):
    browser = menu.browser()
    if name == "up":
        browser.up()
    elif name in ("prev", "next"):
        browser.turn(-1 if name == "prev" else 1)
    menu.scene.remember_folder(browser.folder)


def on_place(menu, index, item):
    browser = menu.browser()
    places = browser.place_list()
    index = int(index)
    if 0 <= index < len(places):
        browser.open(places[index][1])
        menu.scene.remember_folder(browser.folder)


def on_file(menu, index, item):
    browser = menu.browser()
    visible = browser.visible()
    index = int(index)
    if not 0 <= index < len(visible):
        return
    kind, path = visible[index][0], visible[index][2]
    browser.notice = ""
    if kind == "folder":
        browser.open(path)
        menu.scene.remember_folder(path)
        return
    if files.online_only_path(path):
        browser.notice = files.ONLINE_NOTICE
        return
    location, rotation = facing(menu.head, IMAGE_DISTANCE * menu.scale)
    name = menu.scene.add_image(path, location, rotation, IMAGE_SIZE * menu.scale)
    if name and menu.scene.undo_push("Add Image"):
        menu.log.push("object", 1)


def on_sort(menu, name, item):
    menu.browser().set_sort(name)
    if menu.shortcuts is not None:
        menu.shortcuts.prefs.image_sort = menu.browser().sort
        menu.shortcuts.prefs.save()


HANDLERS = {"files": on_files, "place": on_place, "file": on_file, "sort": on_sort}
