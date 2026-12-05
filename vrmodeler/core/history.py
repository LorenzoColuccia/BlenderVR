from .menu import MENU_BUTTON, MENU_HAND

BUTTONS = ("a", "b")


class UndoWatch:
    def __init__(self, grab):
        self.grab = grab
        self.seen = 0

    def update(self, frame, events):
        rest = []
        for event in events:
            if event.button not in BUTTONS or (event.hand, event.button) == (MENU_HAND, MENU_BUTTON):
                rest.append(event)
                continue
            if event.pressed:
                self.seen += 1
                self.grab.drop()
        return rest

    def cancel(self):
        return None

    def view(self):
        return {}
