from . import brush_distance, volume_prefs

BRUSH = "brush"
SHAPE = "shape"
KNIFE = "knife"
DEFORM = "deform"
METRO = "metro"
DEFORM_STRENGTH = 1.0
SHAPE_KINDS = ("sphere", "cube")
SHAPE_SIGNS = ("add", "subtract")
LINE_TOOLS = ("line_project", "line_trim", "line_mask")
SCULPT_TOOLS = (SHAPE, BRUSH) + LINE_TOOLS + (KNIFE, DEFORM, METRO)
EDIT_TOOLS = ("select", "move", "extrude", "inset", "bevel")
MODE_TOOLS = {"SCULPT": SCULPT_TOOLS, "EDIT": EDIT_TOOLS, "OBJECT": ()}
UTILITIES = ("Images", "Modifiers", "Look", "Settings")
COLLECTION = "Collection"
PAGES_ON_RAIL = UTILITIES + (COLLECTION,)
MODE_TABS = {"SCULPT": ("Brushes", "Mask"), "EDIT": ("Mesh",), "OBJECT": ("Object",)}


class ToolState:
    def __init__(self, distance=brush_distance.DEFAULT, volume=None):
        self.tool = BRUSH
        self.mode = "OBJECT"
        self.last = {}
        self.page = {}
        self.utility = None
        self.collection = None
        self.rows_from = 0
        self.window = 0
        self.adding = False
        self.open_mod = None
        self.extend = False
        self.segments = 1
        self.choosing = None
        self.placing = False
        self.note = None
        self.bool_note = None
        self.array_note = None
        self.file_note = None
        self.rulers = []
        self.color_hsv = None
        self.color_note = None
        self.multires_note = None
        self.dyntopo_note = None
        self.shape = SHAPE_KINDS[0]
        self.sign = SHAPE_SIGNS[0]
        self.uniform = True
        self.clay_single = False
        self.clay_new = False
        self.place = None
        self.place_sign = SHAPE_SIGNS[0]
        self.place_note = None
        self.xform = None
        self.gizmo = False
        self.xform_axis = "free"
        self.xform_note = None
        self.brush_distance = distance
        saved = volume_prefs.clean(volume)
        self.object_volume, self.volume_cell = saved["on"], saved["cell"]
        self.deform_strength = DEFORM_STRENGTH
        self.deform_rotate = True
        self.deform_continuous = False
        self.deform_normal = False
        self.deform_falloff = "smooth"

    def sync(self, mode):
        mode = mode if mode in MODE_TOOLS else "OBJECT"
        if mode != self.mode:
            self.last[self.mode] = self.tool
            self.mode = mode
            self.adding = False
            self.clay_new = False
            self.place = None
            self.xform = None
            self.gizmo = False
            tools = MODE_TOOLS[mode]
            if tools:
                remembered = self.last.get(mode)
                fallback = self.tool if self.tool in tools else tools[0]
                self.tool = remembered if remembered in tools else fallback
        return self.mode

    def enter_clay(self):
        self.tool = SHAPE
        self.last["SCULPT"] = SHAPE
        self.clay_new = False

    def choose(self, tool):
        if tool in SCULPT_TOOLS or tool in EDIT_TOOLS:
            self.tool = tool

    def current_page(self):
        if self.utility is not None:
            return self.utility
        tabs = MODE_TABS[self.mode]
        page = self.page.get(self.mode)
        return page if page in tabs else tabs[0]

    def open_collection(self, name):
        same = self.utility == COLLECTION and self.collection == name
        self.utility = None if same else COLLECTION
        self.collection = name
        self.rows_from = 0
        self.adding = False

    def open_page(self, name):
        if name in UTILITIES:
            self.utility = None if self.utility == name else name
        elif name in MODE_TABS[self.mode]:
            self.page[self.mode] = name
            self.utility = None
        else:
            return
        self.adding = False
        self.file_note = None
        self.color_note = None
        self.multires_note = None
        self.dyntopo_note = None
