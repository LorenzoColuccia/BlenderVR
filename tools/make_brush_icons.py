import json
import os
import sys

import bpy
import numpy as np

SIZE = 96
PREFIX = "Brushes/Mesh Sculpt/"
SKIP = ("Simulation",)
ORDER = ("Add & Subtract", "Contrast", "Transform", "Utilities", "Paint")


def catalog_paths(root):
    found = {}
    with open(os.path.join(root, "blender_assets.cats.txt"), encoding="utf-8") as handle:
        for line in handle:
            parts = line.strip().split(":", 2)
            if len(parts) == 3 and not parts[0].startswith("#"):
                found[parts[0]] = parts[1]
    return found


def shrink(brush):
    width, height = brush.preview.image_size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    brush.preview.image_pixels_float.foreach_get(pixels)
    image = pixels.reshape(height, width, 4)
    rows = np.arange(SIZE) * height // SIZE
    cols = np.arange(SIZE) * width // SIZE
    return np.clip(image[rows][:, cols] * 255.0 + 0.5, 0, 255).astype(np.uint8)


def collect(root):
    paths = catalog_paths(root)
    blend = os.path.join(root, "brushes", "essentials_brushes-mesh_sculpt.blend")
    groups, icons = {}, {}
    with bpy.data.temp_data() as data:
        with data.libraries.load(blend, link=True) as (source, target):
            target.brushes = list(source.brushes)
        for brush in data.brushes:
            path = paths.get(brush.asset_data.catalog_id, "") if brush.asset_data else ""
            tab = path.rsplit("/", 1)[-1] if path.startswith(PREFIX) else None
            if tab is None or tab in SKIP:
                continue
            name = str(brush.name)
            groups.setdefault(tab, []).append(name)
            icons[name] = shrink(brush)
        del brush
    return groups, icons


def main(out_dir):
    root = bpy.utils.system_resource("DATAFILES", path="assets")
    groups, icons = collect(root)
    order = {tab: index for index, tab in enumerate(ORDER)}
    tabs = sorted(groups, key=lambda tab: (order.get(tab, len(order)), tab))
    names = sorted(icons)
    catalog = {"blender": bpy.app.version_string, "size": SIZE,
               "tabs": [[tab, sorted(groups[tab])] for tab in tabs], "icons": names}
    with open(os.path.join(out_dir, "brush_catalog.json"), "w", encoding="utf-8") as handle:
        json.dump(catalog, handle, indent=1)
    np.savez_compressed(os.path.join(out_dir, "brush_icons.npz"),
                        icons=np.stack([icons[name] for name in names]))
    print(len(names), "icons", tabs)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join("vrmodeler", "blender", "data"))
