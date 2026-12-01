BRUSH = "brush"
LINE_TOOLS = ("line_project", "line_trim", "line_mask")


class ToolState:
    def __init__(self):
        self.tool = BRUSH
        self.expanded = False
        self.tab = None

    def choose(self, tool):
        if tool == BRUSH or tool in LINE_TOOLS:
            self.tool = tool
