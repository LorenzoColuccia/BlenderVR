import os
import struct
import tempfile
import unittest
from unittest import mock

import numpy as np
from bl import bpy

from vrmodeler.blender import file_ops


def add_sphere(name="Ball", location=(0.0, 0.0, 0.0), radius=0.1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    return obj


def stl_points(path):
    with open(path, "rb") as handle:
        data = handle.read()
    count = struct.unpack("<I", data[80:84])[0]
    records = np.frombuffer(data[84:84 + 50 * count], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return records["v"].reshape(-1, 3)


def obj_points(path):
    with open(path, encoding="utf-8") as handle:
        rows = [line.split()[1:4] for line in handle if line.startswith("v ")]
    return np.array(rows, dtype=np.float64)


class FileCase(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.temp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.temp.name, "VR Modeler")
        patch = mock.patch.object(file_ops, "home_folder", return_value=self.home)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.temp.cleanup)
        self.ball = add_sphere()

    def saved(self, name="model.blend"):
        os.makedirs(self.home, exist_ok=True)
        path = os.path.join(self.home, name)
        bpy.ops.wm.save_as_mainfile(filepath=path)
        return path
