SMOOTH = "smooth_hold"
INVERT = "invert_hold"
PANEL = "panel"
HOLD_ACTIONS = (SMOOTH, INVERT)
HELD = HOLD_ACTIONS + (PANEL,)
SMOOTH_BRUSH = "Smooth"


class QuickMode:
    def __init__(self, scene, sculpt):
        self.scene = scene
        self.sculpt = sculpt
        self.held = {}
        self.saved = None
        self.on_panel = lambda pressed: None

    def hold(self, key, action, pressed):
        if action == PANEL:
            self.on_panel(pressed)
        elif pressed:
            self.held[key] = action
        else:
            self.held.pop(key, None)

    def inverted(self):
        return INVERT in self.held.values()

    def stroke_mode(self):
        return "INVERT" if self.inverted() else "NORMAL"

    def update(self, frame, events):
        self.settle()
        return events

    def settle(self):
        wanted = SMOOTH in self.held.values()
        if wanted == (self.saved is not None) or self.sculpt.strokes:
            return
        if wanted:
            self.swap()
        else:
            self.restore()

    def swap(self):
        if self.scene.current_mode() != "SCULPT":
            return
        name = self.scene.panel_state().get("brush") or ""
        if name == SMOOTH_BRUSH or not self.scene.set_brush(SMOOTH_BRUSH):
            self.saved = ""
        else:
            self.saved = name

    def restore(self):
        if self.saved and self.scene.panel_state().get("brush") == SMOOTH_BRUSH:
            self.scene.set_brush(self.saved)
        self.saved = None

    def cancel(self):
        self.held.clear()
        self.restore()
