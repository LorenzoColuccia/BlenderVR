import os

import bpy
import gpu
import numpy as np

from ..core.icondata import parse_triangles

ICON_SIZE = 96
SCULPT_CATALOG = "Brushes/Mesh Sculpt/"
EXCLUDED_TABS = ("Simulation",)
TAB_ORDER = ("Add & Subtract", "Contrast", "Transform", "Utilities", "Paint")
TOOL_ICONS = {"line_project": "ops.sculpt.line_project", "line_trim": "ops.sculpt.line_trim",
              "line_mask": "ops.sculpt.line_mask"}
CACHE = {"catalog": None, "pixels": {}, "textures": {}, "tools": {}}


def assets_dir():
    return bpy.utils.system_resource("DATAFILES", path="assets") or ""


def catalog_paths():
    found = {}
    path = os.path.join(assets_dir(), "blender_assets.cats.txt")
    if not os.path.exists(path):
        return found
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            parts = line.strip().split(":", 2)
            if len(parts) == 3 and not parts[0].startswith("#"):
                found[parts[0]] = parts[1]
    return found


def tab_name(path):
    if not path.startswith(SCULPT_CATALOG):
        return None
    tab = path.rsplit("/", 1)[-1]
    return None if tab in EXCLUDED_TABS else tab


def shrink(pixels, width, height):
    image = pixels.reshape(height, width, 4)
    rows = np.arange(ICON_SIZE) * height // ICON_SIZE
    cols = np.arange(ICON_SIZE) * width // ICON_SIZE
    return np.ascontiguousarray(image[rows][:, cols], dtype=np.float32)


def read_preview(brush):
    preview = brush.preview
    if preview is None or preview.image_size[0] == 0:
        return None
    width, height = preview.image_size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    preview.image_pixels_float.foreach_get(pixels)
    return shrink(pixels, width, height)


def load():
    if CACHE["catalog"] is not None:
        return CACHE["catalog"]
    groups = {}
    paths = catalog_paths()
    path = os.path.join(assets_dir(), "brushes", "essentials_brushes-mesh_sculpt.blend")
    if os.path.exists(path):
        with bpy.data.temp_data() as data:
            with data.libraries.load(path, link=True) as (source, target):
                target.brushes = list(source.brushes)
            for brush in data.brushes:
                catalog = brush.asset_data.catalog_id if brush.asset_data else ""
                tab = tab_name(paths.get(catalog, ""))
                if tab is None:
                    continue
                groups.setdefault(tab, []).append(brush.name)
                pixels = read_preview(brush)
                if pixels is not None:
                    CACHE["pixels"][brush.name] = pixels
    order = {tab: index for index, tab in enumerate(TAB_ORDER)}
    tabs = sorted(groups, key=lambda tab: (order.get(tab, len(order)), tab))
    CACHE["catalog"] = [(tab, sorted(groups[tab])) for tab in tabs]
    return CACHE["catalog"]


def texture(name):
    textures = CACHE["textures"]
    if name not in textures:
        pixels = CACHE["pixels"].get(name)
        result = None
        if pixels is not None:
            data = gpu.types.Buffer("FLOAT", pixels.size, pixels.ravel())
            result = gpu.types.GPUTexture((ICON_SIZE, ICON_SIZE), format="RGBA32F", data=data)
        textures[name] = result
    return textures[name]


def tool_triangles(tool):
    cache = CACHE["tools"]
    if tool not in cache:
        found = None
        name = TOOL_ICONS.get(tool)
        folder = bpy.utils.system_resource("DATAFILES", path="icons") or ""
        path = os.path.join(folder, f"{name}.dat") if name else ""
        if path and os.path.exists(path):
            with open(path, "rb") as handle:
                found = parse_triangles(handle.read())
        cache[tool] = found
    return cache[tool]
