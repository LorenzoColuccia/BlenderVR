import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import bpy
import gpu
from mathutils import Matrix

from vrmodeler.blender import edit_overlay, icons, panel_draw
from vrmodeler.core import frame_layout, panel, placement
from vrmodeler.core.toolstate import MODE_TABS

PIXELS_PER_METER = 3200
MODS = [{"name": "Mirror", "type": "MIRROR", "show": True,
         "values": {"use_axis:0": True, "use_axis:1": False, "use_axis:2": False}},
        {"name": "Bevel", "type": "BEVEL", "show": True, "values": {"width": 0.01, "segments": 2}},
        {"name": "Subdivision", "type": "SUBSURF", "show": False, "values": {"levels": 2}}]
COLLECTIONS = [{"name": "Collection", "color": "NONE", "count": 5, "show": True, "active": True},
               {"name": "Props", "color": "COLOR_04", "count": 2, "show": True, "active": False},
               {"name": "References", "color": "COLOR_05", "count": 2, "show": False,
                "active": False}]
SCENE_ROWS = [{"name": "Camera", "type": "CAMERA", "selected": False, "show": True},
              {"name": "Cube", "type": "MESH", "selected": False, "show": True},
              {"name": "Cube.001", "type": "MESH", "selected": False, "show": False},
              {"name": "Screenshot 2026-12-03 183602", "type": "IMAGE", "selected": True,
               "show": True},
              {"name": "Sun", "type": "LIGHT", "selected": False, "show": False}]
STATES = {
    "collection": {"mode": "OBJECT", "page": "Collection", "object": "Cube",
                   "collection": "Collection", "selected_count": 1,
                   "outliner": {"name": "Collection", "total": 5, "start": 0, "rows": SCENE_ROWS,
                                "show": True, "root": False, "active": True}},
    "mask": {"mode": "SCULPT", "tool": "line_mask", "brush": "Draw", "radius": 0.04,
             "strength": 0.6, "direction": "ADD", "mirror": (False, False, False), "voxel": 0.005,
             "voxel_faces": 47600.0, "page": "Mask", "object": "Head", "fps": 72.0},
    "sculpt": {"mode": "SCULPT", "tool": "brush", "brush": "Clay Strips", "radius": 0.04, "voxel": 0.005,
               "voxel_faces": 47600.0, "strength": 0.6, "direction": "ADD", "mirror": (True, False, False),
               "stabilizer": 0.02, "page": "Brushes", "object": "Head", "fps": 72.0},
    "shape": {"mode": "SCULPT", "tool": "shape", "brush": "Draw", "radius": 0.05, "shape": "sphere",
              "sign": "add", "voxel": 0.005, "voxel_faces": 47600.0, "mirror": (False, False, False),
              "page": "Brushes", "object": "Head", "fps": 72.0},
    "shape_cube": {"mode": "SCULPT", "tool": "shape", "brush": "Draw", "radius": 0.032, "shape": "cube",
                   "sign": "subtract", "voxel": 0.005, "voxel_faces": 47600.0,
                   "mirror": (False, False, False), "page": "Brushes", "object": "Head",
                   "note": "No change (inside or bad mesh)"},
    "knife": {"mode": "SCULPT", "tool": "knife", "brush": "Draw", "radius": 0.05, "voxel": 0.005,
              "voxel_faces": 47600.0, "mirror": (False, False, False), "page": "Brushes",
              "object": "Head", "note": "Cut in two: Head + Head.001"},
    "sculpt_all": {"mode": "SCULPT", "tool": "line_project", "brush": "Draw", "radius": 0.04,
                   "strength": 0.6, "direction": "ADD", "mirror": (False, False, False),
                   "page": "Brushes", "expanded": True, "cat": "Transform", "object": "Head"},
    "edit": {"mode": "EDIT", "tool": "extrude", "select_mode": (False, False, True),
             "page": "Mesh", "object": "Cube", "counts": (4, 8), "fps": 90.0},
    "modifiers": {"mode": "OBJECT", "page": "Modifiers", "modifiers": MODS,
                  "open_mod": "Bevel", "object": "Cube"},
    "object": {"mode": "OBJECT", "page": "Object", "object": "Cube",
               "bool_note": "Bool -: Cube with Cube.001"},
    "place": {"mode": "OBJECT", "page": "Object", "object": "Cube", "place": "cube",
              "place_sign": "subtract"},
    "xform": {"mode": "OBJECT", "page": "Object", "object": "Cube", "xform": "rotate",
              "xform_axis": "z", "xform_note": "Rotate 35 deg"},
    "origin": {"mode": "OBJECT", "page": "Object", "object": "Cube", "xform": "origin",
               "xform_axis": "free"},
    "gizmo": {"mode": "OBJECT", "page": "Object", "object": "Cube", "gizmo": "local",
              "place": "cone", "place_sign": "add", "xform_note": "Rotate 35 deg"},
    "deform": {"mode": "SCULPT", "tool": "deform", "brush": "Draw", "radius": 0.06, "voxel": 0.005,
               "voxel_faces": 48000.0, "object": "Head", "mirror": (True, False, False), "page": "Brushes",
               "direction": None, "strength": 0.5, "stabilizer": 0.02, "deform_distance": 0.3,
               "deform_strength": 0.8, "deform_rotate": True, "note": "Deformed 1432 vertices"},
    "array": {"mode": "OBJECT", "page": "Object", "object": "Cube",
              "array": {"mode": "CIRCULAR", "count": 8, "spacing": 1.25, "angle": 270,
                        "radius": 0.3, "axis": 2, "sign": 1, "size": 0.2},
              "array_note": "Array Circular: 8 copies"},
    "look": {"mode": "SCULPT", "tool": "brush", "page": "Look", "object": "Head", "brush": "Draw",
             "radius": 0.04, "strength": 0.5, "direction": "ADD", "mirror": (False, False, False),
             "look": {"type": "SOLID", "light": "MATCAP", "color": "SINGLE", "world": False,
                      "cavity": True, "outline": False, "xray": False, "floor": True,
                      "name": "clay_brown.exr", "index": 0, "count": 27},
             "lens": "medium"},
    "look_wire": {"mode": "OBJECT", "page": "Look", "object": "Cube",
                  "look": {"type": "WIREFRAME", "light": "STUDIO", "color": "MATERIAL",
                           "world": True, "cavity": False, "outline": False, "xray": True,
                           "floor": True, "name": None, "index": -1, "count": 0}},
    "settings": {"mode": "OBJECT", "page": "Settings", "object": "Cube",
                 "settings": {"shortcuts": {"right:a": "undo", "right:b": "redo",
                                            "left:a": "mode_edit", "left:b": "panel",
                                            "right:stick_click": "delete",
                                            "left:stick_click": "home"},
                              "outline": "corners", "status": False, "hints": True, "distance": 0.3, "axes": True, "halo": True, "choosing": None,
                              "capture": None, "assigned": "right:stick_click",
                              "placing": False, "placement": placement.DEFAULTS,
                              "start": {"distance": 0.8, "height": 0.5}}},
    "settings_place": {"mode": "OBJECT", "page": "Settings", "object": "Cube",
                       "settings": {"shortcuts": {}, "outline": "corners", "status": False, "hints": True, "distance": 0.3, "axes": True, "halo": True,
                                    "choosing": None, "capture": None, "assigned": None,
                                    "placing": True,
                                    "start": {"distance": 0.8, "height": 0.5},
                                    "placement": {**placement.DEFAULTS, "side": -0.03,
                                                  "tilt": 10.0, "turn": -15.0, "size": 1.1}}},
    "images": {"mode": "SCULPT", "tool": "brush", "page": "Images", "object": "Head",
               "brush": "Draw", "radius": 0.04, "strength": 0.5, "direction": "ADD",
               "mirror": (True, False, False),
               "files": {"folder": "C:\\Users\\lorenzo\\Pictures\\Reference", "page": 0,
                         "pages": 2, "error": None, "can_up": True, "sort": "newest",
                         "places": [("Home", ""), ("Desktop", ""), ("Pictures", ""),
                                    ("Downloads", ""), ("Documents", ""), ("OneDrive", ""),
                                    ("C:", ""), ("D:", "")],
                         "entries": [("folder", "Anatomy", ""), ("folder", "Cars", "")]
                         + [("image", f"ref_{i:02d}.jpg", f"/nope/{i}.jpg") for i in range(10)]}},
}


def state_for(name):
    state = dict({"collections": COLLECTIONS}, **STATES[name], can_edit=True)
    state["tabs"] = MODE_TABS[state["mode"]]
    state["catalog"] = icons.load()
    from vrmodeler.core import pages
    state["status"] = pages.status(state)
    return state


def write_png(path, width, height, rgba):
    rows = b"".join(b"\x00" + bytes(rgba[(height - 1 - y) * width * 4:(height - y) * width * 4])
                    for y in range(height))
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    with open(path, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def ortho(x0, x1, y0, y1):
    return Matrix(((2.0 / (x1 - x0), 0.0, 0.0, -(x1 + x0) / (x1 - x0)),
                   (0.0, 2.0 / (y1 - y0), 0.0, -(y1 + y0) / (y1 - y0)),
                   (0.0, 0.0, -1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))


def capture(width, height, bounds, draw, path, background=(0.05, 0.05, 0.05, 1.0)):
    offscreen = gpu.types.GPUOffScreen(width, height)
    with offscreen.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=background)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_matrix(Matrix.Identity(4))
            gpu.matrix.load_projection_matrix(ortho(*bounds))
            for _ in range(10):
                draw()
        buffer = fb.read_color(0, 0, width, height, 4, 0, "UBYTE")
    offscreen.free()
    buffer.dimensions = width * height * 4
    write_png(path, width, height, list(buffer))
    return path


def render(name, folder, hover=None, back=False):
    built = frame_layout.layout(state_for(name))
    data = {"pose": ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 1.0), "height": built.height,
            "items": built.items, "regions": built.regions, "hover": hover, "back": back,
            "border": built.border, "accent": built.accent}
    path = os.path.join(folder, f"panel_{name}{'_back' if back else ''}.png")
    return capture(int(panel.WIDTH * PIXELS_PER_METER), int(built.height * PIXELS_PER_METER),
                   (-panel.WIDTH / 2.0, panel.WIDTH / 2.0, -built.height, 0.0),
                   lambda: panel_draw.draw_panel(data), path)


def render_hints(folder):
    from vrmodeler.core import hand_hints, shortcuts
    from vrmodeler.core.toolstate import ToolState
    rows = hand_hints.lines(shortcuts.DEFAULTS, "OBJECT", ToolState(), False)
    item = {"pose": ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 1.0), "lines": rows}
    return capture(600, 300, (-0.1, 0.1, -0.01, 0.14), lambda: panel_draw.draw_hints(item),
                   os.path.join(folder, "hints.png"), (0.3, 0.3, 0.35, 1.0))


def main():
    folder = sys.argv[-1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    gpu.init()
    print("edit shader", "ok" if edit_overlay.shader() is not None else edit_overlay.STATE["failed"])
    hovers = {"edit": "tool:inset", "sculpt": "brush:Clay"}
    for name in STATES:
        print(render(name, folder, hovers.get(name)))
    print(render("sculpt", folder, back=True))
    render_hints(folder)
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == "__main__":
    main()
