import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import fakes
from test_interface import UiSession
from test_menu import HEAD
from vrmodeler.core import files, frame_layout, mathx
from vrmodeler.core.image_actions import facing
from vrmodeler.core.inputs import Frame
from vrmodeler.core.session import Session
from vrmodeler.core.undolog import Entry


def touch(path):
    with open(path, "wb") as handle:
        handle.write(b"x")


class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        for name in ("b_dir", "A_dir", ".hidden", "$Recycle"):
            os.mkdir(os.path.join(self.root, name))
        for name in ("z.PNG", "a.jpg", "notes.txt", "c.webp"):
            touch(os.path.join(self.root, name))

    def tearDown(self):
        self.temp.cleanup()

    def test_listing_sorting_paging_and_up(self):
        browser = files.Browser(self.root, home=self.root, places=[("Home", self.root)])
        names = [(entry[0], entry[1]) for entry in browser.listing()]
        self.assertEqual(names, [("folder", "A_dir"), ("folder", "b_dir"), ("image", "a.jpg"),
                                 ("image", "c.webp"), ("image", "z.PNG")])
        for i in range(20):
            touch(os.path.join(self.root, f"img{i:02d}.png"))
        browser.open(self.root)
        self.assertEqual(browser.pages(), 3)
        browser.turn(5)
        self.assertEqual(browser.page, 2)
        self.assertEqual(len(browser.visible()), 25 - 2 * files.PAGE)
        browser.open(os.path.join(self.root, "A_dir"))
        self.assertEqual(browser.view()["entries"], [])
        browser.up()
        self.assertEqual(os.path.normpath(browser.folder), os.path.normpath(self.root))

    def test_newest_first_keeps_images_before_folders(self):
        for index, name in enumerate(("z.PNG", "a.jpg", "c.webp")):
            os.utime(os.path.join(self.root, name), (1000 + index * 100, 1000 + index * 100))
        browser = files.Browser(self.root, home=self.root, places=[], sort="newest")
        self.assertEqual([e[1] for e in browser.listing()],
                         ["c.webp", "a.jpg", "z.PNG", "A_dir", "b_dir"])
        browser.turn(1)
        browser.set_sort("name")
        self.assertEqual(browser.page, 0)
        self.assertEqual(browser.listing()[0][1], "A_dir")
        self.assertEqual(files.Browser(self.root, sort="bogus").sort, "name")

    def test_missing_folder_and_places(self):
        browser = files.Browser(self.root, home=self.root, places=[])
        browser.open(os.path.join(self.root, "missing"))
        view = browser.view()
        self.assertEqual(view["entries"], [])
        self.assertTrue(view["error"])
        found = files.find_places("H", isdir=lambda p: p in ("H/Pictures", "C:\\"), windows=True)
        self.assertEqual([label for label, _ in found], ["Home", "Pictures", "C:"])
        self.assertTrue(files.short("x" * 80).startswith("..."))

    def test_online_only_files_are_recognized_from_the_windows_attributes(self):
        local = SimpleNamespace(st_file_attributes=0x20, st_size=10)
        offline = SimpleNamespace(st_file_attributes=files.OFFLINE | 0x20, st_size=10)
        recall = SimpleNamespace(st_file_attributes=files.RECALL_ON_DATA_ACCESS, st_size=10)
        on_open = SimpleNamespace(st_file_attributes=files.RECALL_ON_OPEN, st_size=10)
        plain = SimpleNamespace(st_size=10)
        self.assertEqual([files.online_only(i) for i in (local, offline, recall, on_open, plain)],
                         [False, True, True, True, False])
        self.assertTrue(files.online_only_path("x", stat=lambda path: recall))
        self.assertFalse(files.online_only_path("x", stat=lambda path: local))

        def missing(path):
            raise FileNotFoundError(path)

        self.assertFalse(files.online_only_path("x", stat=missing))
        self.assertTrue(files.thumbnail_allowed(local))
        self.assertFalse(files.thumbnail_allowed(recall))
        huge = SimpleNamespace(st_file_attributes=0x20, st_size=files.MAX_THUMBNAIL_BYTES + 1)
        self.assertFalse(files.thumbnail_allowed(huge))
        edge = SimpleNamespace(st_file_attributes=0x20, st_size=files.MAX_THUMBNAIL_BYTES)
        self.assertTrue(files.thumbnail_allowed(edge))

    def test_notice_is_cleared_by_every_navigation(self):
        browser = files.Browser(self.root, home=self.root, places=[])
        for action in (lambda: browser.turn(1), lambda: browser.set_sort("newest"),
                       lambda: browser.open(self.root), browser.up):
            browser.notice = files.ONLINE_NOTICE
            self.assertEqual(browser.view()["notice"], files.ONLINE_NOTICE)
            action()
            self.assertEqual(browser.view()["notice"], "")

    def test_facing_pose_looks_back_at_the_head(self):
        head = (HEAD[0], mathx.q_look((0.0, 1.0, 0.0)))
        location, rotation = facing(head, 0.5)
        self.assertLess(mathx.distance(location, mathx.add(HEAD[0], (0.0, 0.5, 0.0))), 1e-9)
        normal = mathx.q_rotate(rotation, (0.0, 0.0, 1.0))
        self.assertLess(mathx.distance(normal, (0.0, -1.0, 0.0)), 1e-9)
        self.assertLess(mathx.distance(mathx.q_rotate(rotation, (0.0, 1.0, 0.0)), (0, 0, 1)), 1e-9)


class ImagePageTests(UiSession):
    def setUp(self):
        super().setUp()
        self.temp = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.temp.name, "refs"))
        touch(os.path.join(self.temp.name, "refs", "front.png"))
        self.scene.folder = self.temp.name

    def tearDown(self):
        self.temp.cleanup()

    def test_browse_into_a_folder_and_add_an_image(self):
        self.step()
        self.click("ptab:Images")
        items = self.items()
        self.assertEqual(items["file:0"].label, "refs")
        self.assertEqual(items["file:0"].icon, ("glyph", "folder"))
        self.click("file:0")
        items = self.items()
        self.assertEqual(items["file:0"].icon[0], "thumb")
        self.assertTrue(self.scene.folder.endswith("refs"))
        self.click("file:0")
        name, path, size = self.scene.images[0]
        self.assertEqual(name, "front")
        self.assertAlmostEqual(size, 0.3)
        self.assertEqual(self.scene.undo_steps, ["Add Image"])
        self.assertEqual(self.session.undo_log.last(), Entry("object", 1))
        self.click("files:up")
        self.assertEqual(self.items()["file:0"].label, "refs")
        self.click("sort:newest")
        self.assertTrue(self.items()["sort:newest"].on)
        self.assertEqual(self.scene.preferences["image_sort"], "newest")
        self.session.menu.files = None
        self.step()
        self.assertEqual(self.session.menu.browser().sort, "newest")


    def test_online_only_image_is_not_added_and_says_why(self):
        self.step()
        self.click("ptab:Images")
        self.click("file:0")
        with mock.patch.object(files, "online_only_path", return_value=True):
            self.click("file:0")
        self.assertEqual(self.scene.images, [])
        self.assertEqual(self.items()["pageinfo"].label, files.ONLINE_NOTICE)
        self.click("file:0")
        self.assertEqual(len(self.scene.images), 1)
        self.assertTrue(self.items()["pageinfo"].label.startswith("Page"))


class ImageGrabTests(unittest.TestCase):
    def test_images_can_be_grabbed_while_sculpting(self):
        scene = fakes.FakeScene()
        scene.add("Blob", (0.0, 2.0, 1.0), radius=0.3)
        scene.sculpt_object = "Blob"
        scene.add_image("C:/refs/side.png", (0.6, 0.5, 1.2), mathx.IDENTITY_Q, 0.3)
        session = Session(scene)
        hand = fakes.hand_at((0.6, 0.5, 1.2), squeeze=1.0)
        session.step(Frame(t=1, head=HEAD, right=hand, left=fakes.Hand()))
        self.assertEqual(session.grab.held_names(), {"side"})
        built = frame_layout.layout({"mode": "SCULPT", "page": "Images", "tabs": ("Images",),
                                     "files": {"folder": "C:/x", "entries": [], "page": 0,
                                               "pages": 1, "places": [("Home", "C:/")],
                                               "error": None, "can_up": False}})
        keys = [item.key for item in built.items]
        self.assertIn("place:0", keys)
        self.assertIn("empty", keys)


if __name__ == "__main__":
    unittest.main()
