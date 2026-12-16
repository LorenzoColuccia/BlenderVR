import json
import os

import bpy
import gpu
import numpy as np

from ..core.icondata import parse_triangles

DATA = os.path.join(os.path.dirname(__file__), "data")
TOOL_ICONS = {"shape": "ops.mesh.primitive_sphere_add_gizmo",
              "shape_cube": "ops.mesh.primitive_cube_add_gizmo",
              "line_project": "ops.sculpt.line_project", "line_trim": "ops.sculpt.line_trim",
              "line_mask": "ops.sculpt.line_mask", "knife": "ops.mesh.knife_tool",
              "deform": "ops.transform.tosphere", "metro": "ops.view3d.ruler",
              "select": "ops.generic.select",
              "move": "ops.transform.translate", "rotate": "ops.transform.rotate",
              "scale": "ops.transform.resize", "origin": "ops.generic.cursor", "extrude": "ops.mesh.extrude_region_move",
              "inset": "ops.mesh.inset", "bevel": "ops.mesh.bevel"}
NEW_TEXTURES_PER_FRAME = 4
CACHE = {"catalog": None, "size": 0, "pixels": {}, "textures": {}, "tools": {}, "budget": 0}


def new_frame():
    CACHE["budget"] = NEW_TEXTURES_PER_FRAME


def load():
    if CACHE["catalog"] is not None:
        return CACHE["catalog"]
    catalog = []
    try:
        with open(os.path.join(DATA, "brush_catalog.json"), encoding="utf-8") as handle:
            info = json.load(handle)
        with np.load(os.path.join(DATA, "brush_icons.npz")) as archive:
            stack = archive["icons"]
        CACHE["size"] = int(info["size"])
        for index, name in enumerate(info["icons"]):
            CACHE["pixels"][name] = stack[index]
        catalog = [(tab, list(names)) for tab, names in info["tabs"]]
    except (OSError, KeyError, ValueError):
        catalog = []
    CACHE["catalog"] = catalog
    return catalog


def texture(name):
    textures = CACHE["textures"]
    if name not in textures:
        if CACHE["budget"] <= 0:
            return None
        CACHE["budget"] -= 1
        pixels = CACHE["pixels"].get(name)
        result = None
        if pixels is not None:
            values = (pixels.astype(np.float32) / 255.0).ravel().tolist()
            size = CACHE["size"]
            data = gpu.types.Buffer("FLOAT", len(values), values)
            result = gpu.types.GPUTexture((size, size), format="RGBA32F", data=data)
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
