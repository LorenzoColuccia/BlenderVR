BRUSH = "brush"
LINE_TOOLS = ("line_project", "line_trim", "line_mask")
SCULPT_TOOLS = (BRUSH,) + LINE_TOOLS
EDIT_TOOLS = ("select", "move", "extrude", "inset", "bevel")
MODE_TOOLS = {"SCULPT": SCULPT_TOOLS, "EDIT": EDIT_TOOLS, "OBJECT": ()}
MODE_TABS = {"SCULPT": ("Brushes", "Images", "Modifiers", "Settings"),
             "EDIT": ("Mesh", "Images", "Modifiers", "Settings"),
             "OBJECT": ("Object", "Images", "Modifiers", "Settings")}


class ToolState:
    def __init__(self):
        self.tool = BRUSH
        self.mode = "OBJECT"
        self.last = {}
        self.expanded = False
        self.tab = None
        self.page = {}
        self.adding = False
        self.open_mod = None
        self.extend = False
        self.segments = 1
        self.choosing = None

    def sync(self, mode):
        mode = mode if mode in MODE_TOOLS else "OBJECT"
        if mode != self.mode:
            self.last[self.mode] = self.tool
            self.mode = mode
            self.adding = False
            tools = MODE_TOOLS[mode]
            if tools:
                remembered = self.last.get(mode)
                fallback = self.tool if self.tool in tools else tools[0]
                self.tool = remembered if remembered in tools else fallback
        return self.mode

    def choose(self, tool):
        if tool in SCULPT_TOOLS or tool in EDIT_TOOLS:
            self.tool = tool

    def current_page(self):
        tabs = MODE_TABS[self.mode]
        page = self.page.get(self.mode)
        return page if page in tabs else tabs[0]

    def open_page(self, name):
        if name in MODE_TABS[self.mode]:
            for mode, tabs in MODE_TABS.items():
                if name in tabs:
                    self.page[mode] = name
            self.adding = False
